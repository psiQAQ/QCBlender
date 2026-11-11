"""Submit and recover serial Gaussian jobs on a preconfigured SSH host."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import time


GIB = 1024 ** 3
JOB_SECONDS = 12 * 3600
TOTAL_SECONDS = 72 * 3600
REMOTE_BYTES = 8 * GIB
NORMAL_END = "Normal termination of Gaussian 16"
GAUSSIAN_ENV = '''export g16root="$HOME/gaussian"
. "$g16root/g16/bsd/g16.profile" || exit
export GAUSS_SCRDIR="$TUTORIAL_SCRATCH"
'''


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def gaussian_root():
    return Path.home() / "gaussian"


def result_root():
    return gaussian_root() / "results" / "tutorial-rewrite"


def scratch_root():
    return gaussian_root() / "scratch" / "tutorial-rewrite"


def job_name(name):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", name):
        raise ValueError(f"Invalid job name: {name!r}")
    return name


def receipt_path(work):
    return work / "run.json"


def save(work, receipt):
    pending = work / "run.json.pending"
    pending.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    pending.replace(receipt_path(work))


def process_alive(pid):
    try:
        return pid is not None and (Path("/proc") / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


def remote_sizes():
    paths = [str(path) for path in (result_root(), scratch_root()) if path.exists()]
    if not paths:
        return 0
    lines = subprocess.check_output(["du", "-s", "--block-size=1", *paths], text=True).splitlines()
    return sum(int(line.split(maxsplit=1)[0]) for line in lines)


def gaussian_pids():
    active = []
    for path in Path("/proc").iterdir():
        if not path.name.isdigit():
            continue
        try:
            if path.stat().st_uid == os.getuid() and re.fullmatch(r"g16|l\d+\.exe", (path / "comm").read_text().strip()):
                if process_alive(int(path.name)):
                    active.append(int(path.name))
        except (OSError, ProcessLookupError):
            continue
    return active


def status():
    jobs = []
    for path in sorted(result_root().glob("*/run.json")):
        receipt = json.loads(path.read_text())
        if receipt["state"] in {"submitted", "running", "formatting"}:
            receipt["runner_alive"] = process_alive(receipt.get("runner_pid"))
            receipt["process_alive"] = process_alive(receipt.get("pid"))
            log = path.parent / "output.log"
            receipt["log_bytes"] = log.stat().st_size if log.exists() else 0
            if log.exists():
                with log.open("rb") as stream:
                    stream.seek(max(0, receipt["log_bytes"] - 2400))
                    receipt["log_tail"] = stream.read().decode("ascii", errors="replace").splitlines()[-7:]
        jobs.append(receipt)
    return {"jobs": jobs, "used_wall_seconds": sum(job.get("wall_seconds", 0) for job in jobs),
            "remote_allocated_bytes": remote_sizes(), "active_gaussian_pids": gaussian_pids()}


def link_checkpoints(source):
    result = []
    for link in source.split("--Link1--"):
        headers = {line.split("=", 1)[0].lower(): line.split("=", 1)[1]
                   for line in link.strip().splitlines() if line.startswith("%") and "=" in line}
        checkpoint = headers.get("%chk", "")
        if headers.get("%nprocshared") != "8" or headers.get("%mem", "").upper() != "8GB":
            raise ValueError("Every Link1 must use 8 shared threads and 8 GB")
        if not re.fullmatch(r"result\.chk|step-\d{3}\.chk", checkpoint):
            raise ValueError("Every Link1 must write an owned checkpoint basename")
        result.append(checkpoint)
    return result


def remote_launch(name, source, checkpoint, runner_source):
    import fcntl

    root = result_root()
    root.mkdir(parents=True, exist_ok=True)
    scratch_root().mkdir(parents=True, exist_ok=True)
    with (root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        preflight = status()
        if preflight["active_gaussian_pids"] or any(job["state"] in {"submitted", "running", "formatting"}
                                                    for job in preflight["jobs"]):
            raise RuntimeError("A Gaussian job is active or has an unresolved run receipt")
        remaining = int(TOTAL_SECONDS - preflight["used_wall_seconds"])
        if remaining <= 0:
            raise RuntimeError("Cumulative Gaussian wall-time budget exhausted")
        memory_kib = next(int(line.split()[1]) for line in Path("/proc/meminfo").read_text().splitlines()
                          if line.startswith("MemAvailable:"))
        if memory_kib * 1024 < 10 * GIB:
            raise RuntimeError("Gaussian launch requires at least 10 GiB available host memory")
        if shutil.disk_usage(root).free < 10 * GIB or preflight["remote_allocated_bytes"] >= REMOTE_BYTES:
            raise RuntimeError("Insufficient free disk or remote science storage budget exhausted")
        if not (gaussian_root() / "g16" / "g16").is_file():
            raise RuntimeError("Existing Gaussian binary unavailable")
        checkpoints = link_checkpoints(source)
        if checkpoint:
            if set(checkpoints) != {"result.chk"}:
                raise ValueError("Checkpoint-seeded jobs must use result.chk")
            old_work = root / job_name(checkpoint)
            if json.loads(receipt_path(old_work).read_text())["state"] != "completed":
                raise ValueError(f"Checkpoint source job did not complete: {checkpoint}")
        work = root / job_name(name)
        scratch = scratch_root() / name
        if work.exists() or scratch.exists():
            raise FileExistsError(name)
        work.mkdir()
        scratch.mkdir()
        (work / "input.gjf").write_text(source, encoding="ascii")
        if checkpoint:
            shutil.copyfile(old_work / "result.chk", work / "result.chk")
        (work / "runner.py").write_text(runner_source, encoding="utf-8")
        receipt = dict(name=name, checkpoint=checkpoint, state="submitted", submitted_utc=utc(),
                       wall_limit_seconds=min(remaining, JOB_SECONDS), source_sha256=hashlib.sha256(source.encode("ascii")).hexdigest())
        save(work, receipt)
        with (work / "runner.log").open("wb") as log:
            runner = subprocess.Popen([sys.executable, "runner.py", "remote-worker", name], cwd=work,
                                      stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                      pass_fds=(lock.fileno(),), start_new_session=True)
        return {"name": name, "runner_pid": runner.pid, "wall_limit_seconds": receipt["wall_limit_seconds"]}


def run_job(name):
    work = result_root() / job_name(name)
    receipt = json.loads(receipt_path(work).read_text())
    started = time.monotonic()
    env = dict(os.environ, LC_ALL="C", TUTORIAL_SCRATCH=str(scratch_root() / name))
    command = GAUSSIAN_ENV + 'exec nice -n 10 "$g16root/g16/g16"'
    bash = ["bash", "--noprofile", "--norc", "-c"]
    try:
        with (work / "input.gjf").open("rb") as inp, (work / "output.log").open("wb") as out, (work / "stderr.log").open("wb") as err:
            process = subprocess.Popen([*bash, command], cwd=work, env=env, stdin=inp, stdout=out, stderr=err,
                                       start_new_session=True)
            receipt.update(state="running", runner_pid=os.getpid(), pid=process.pid, started_utc=utc(),
                           command="nice -n 10 g16 < input.gjf", peak_remote_allocated_bytes=remote_sizes())
            save(work, receipt)
            while True:
                try:
                    remaining = receipt["wall_limit_seconds"] - (time.monotonic() - started)
                    receipt["gaussian_exit_code"] = process.wait(timeout=max(0, min(10, remaining)))
                    break
                except subprocess.TimeoutExpired:
                    elapsed = time.monotonic() - started
                    used = remote_sizes()
                    receipt["peak_remote_allocated_bytes"] = max(used, receipt["peak_remote_allocated_bytes"])
                    if elapsed < receipt["wall_limit_seconds"] and used < REMOTE_BYTES:
                        continue
                    receipt["stop_reason"] = "job time limit" if elapsed >= receipt["wall_limit_seconds"] else "remote disk budget"
                    os.killpg(process.pid, signal.SIGTERM)
                    try:
                        receipt["gaussian_exit_code"] = process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid, signal.SIGKILL)
                        receipt["gaussian_exit_code"] = process.wait()
                    break
        output = (work / "output.log").read_text(encoding="ascii", errors="replace")
        receipt["normal_terminations"] = output.count(NORMAL_END)
        if receipt["gaussian_exit_code"] != 0 or NORMAL_END not in output[-6000:]:
            raise RuntimeError("Gaussian did not terminate normally")
        checkpoints = link_checkpoints((work / "input.gjf").read_text())
        if receipt["normal_terminations"] != len(checkpoints):
            raise RuntimeError("Gaussian did not finish every Link1 job")
        receipt["state"] = "formatting"
        save(work, receipt)
        fmt = GAUSSIAN_ENV + 'exec "$g16root/g16/formchk" "$1" "$2"'
        with (work / "formchk.log").open("wb") as log:
            for native in dict.fromkeys(checkpoints):
                fchk = Path(native).with_suffix(".fchk").name
                remaining = receipt["wall_limit_seconds"] - (time.monotonic() - started)
                if remaining <= 0:
                    raise RuntimeError("No wall time remains for formchk")
                if remote_sizes() >= REMOTE_BYTES:
                    raise RuntimeError("No remote storage remains for formchk")
                result = subprocess.run([*bash, fmt, "formchk", native, fchk], cwd=work, env=env, stdin=subprocess.DEVNULL,
                                        stdout=log, stderr=subprocess.STDOUT, timeout=min(120, remaining))
                receipt["formchk_exit_code"] = result.returncode
                if result.returncode or not (work / fchk).is_file():
                    raise RuntimeError(f"formchk did not produce {fchk}")
        receipt["state"] = "completed"
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        receipt.update(state="failed", error=str(exc))
    finally:
        receipt.update(finished_utc=utc(), wall_seconds=round(time.monotonic() - started, 3),
                       final_remote_allocated_bytes=remote_sizes())
        save(work, receipt)


def file_name(filename):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", filename):
        raise ValueError(f"Invalid result filename: {filename!r}")
    return filename


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def remote_bundle(name, filenames):
    work = result_root() / job_name(name)
    if json.loads(receipt_path(work).read_text())["state"] not in {"completed", "failed"}:
        raise RuntimeError("Only settled job files can be recovered")
    sources = {file_name(name): work / name for name in filenames}
    for source in sources.values():
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"Expected a regular result file: {source.name}")
    manifest = {name: {"bytes": source.stat().st_size, "sha256": sha256(source)} for name, source in sources.items()}
    with tarfile.open(fileobj=sys.stdout.buffer, mode="w|gz", compresslevel=3) as archive:
        for name, source in sources.items():
            archive.add(source, arcname=name, recursive=False)
    print(json.dumps(manifest), file=sys.stderr)


def call(host, private, expression, label, output=None):
    source = Path(__file__).read_text(encoding="utf-8")
    code = ("namespace = {'__name__': 'tutorial_science_remote'}\n"
            f"exec(compile({source!r}, '<tutorial-science-controller>', 'exec'), namespace)\n"
            f"exec({expression!r}, namespace)\n")
    command = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=8",
               host, "python3 -"]
    private.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            return call_once(command, code, private, label, output)
        except ConnectionError:
            if attempt == 2:
                raise
            time.sleep(2)


def call_once(command, code, private, label, output):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    stderr = private / f"{stamp}-{label}.stderr"
    receipt = private / f"{stamp}-{label}.json"
    with stderr.open("xb") as err:
        result = subprocess.run(command, input=code.encode("utf-8"), stderr=err,
                                stdout=output if output is not None else subprocess.PIPE, timeout=300)
    record = {"exit_code": result.returncode, "label": label, "utc": utc(), "command": command}
    if output is None:
        record["stdout"] = result.stdout.decode("utf-8", errors="replace")
    elif not result.returncode:
        record["remote_file"] = json.loads(stderr.read_text(encoding="utf-8").splitlines()[-1])
    receipt.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    if result.returncode:
        message = stderr.read_text(errors="replace").strip() or f"SSH exited {result.returncode}"
        if result.returncode == 255 and message.casefold().startswith("ssh: could not resolve hostname "):
            raise ConnectionError(message)  # Host resolution failed before any remote command ran.
        raise RuntimeError(message)
    return record.get("stdout", record.get("remote_file"))


def recover_files(host, private, name, destination, filenames):
    destination.mkdir(parents=True, exist_ok=True)
    temporary = destination / "transfer.tar.gz.partial"
    with temporary.open("xb") as stream:
        manifest = call(host, private, f"remote_bundle({name!r}, {filenames!r})", f"get-{name}", stream)
    if set(manifest) != set(filenames):
        raise RuntimeError("Remote archive file list differs from request")
    with tarfile.open(temporary, "r:gz") as archive:
        members = archive.getmembers()
        if (len(members) != len(manifest) or any(not member.isfile() for member in members)
                or {member.name for member in members} != set(manifest)):
            raise RuntimeError("Archive contains unexpected result entries")
        for member in members:
            expected = manifest[member.name]
            if member.size != expected["bytes"]:
                raise RuntimeError(f"Archive length differs for {member.name}")
            target = destination / member.name
            if target.exists():
                if expected != {"bytes": target.stat().st_size, "sha256": sha256(target)}:
                    raise RuntimeError(f"Existing file differs from remote result: {target}")
                continue
            pending = target.with_suffix(target.suffix + ".partial")
            with pending.open("xb") as output, archive.extractfile(member) as source:
                shutil.copyfileobj(source, output)
            if expected != {"bytes": pending.stat().st_size, "sha256": sha256(pending)}:
                raise RuntimeError(f"Transferred scientific file differs from remote source: {member.name}")
            pending.rename(target)
    temporary.unlink()  # All extracted members have been verified against the remote files.
    print(json.dumps({"job": name, "files": len(manifest), "bytes": sum(item["bytes"] for item in manifest.values())}))


def main():
    if sys.argv[1:2] == ["remote-worker"]:
        run_job(sys.argv[2])
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True)
    parser.add_argument("--private", type=Path, required=True)
    subcommands = parser.add_subparsers(dest="action", required=True)
    launch = subcommands.add_parser("launch")
    launch.add_argument("name", type=job_name)
    launch.add_argument("input", type=Path)
    launch.add_argument("--checkpoint", type=job_name)
    subcommands.add_parser("status")
    recover = subcommands.add_parser("recover")
    recover.add_argument("name", type=job_name)
    recover.add_argument("destination", type=Path)
    recover.add_argument("files", nargs="+", type=file_name)
    args = parser.parse_args()
    if args.action == "status":
        print(call(args.host, args.private, "print(json.dumps(status()))", "status").strip())
    elif args.action == "launch":
        input_text = args.input.read_text(encoding="ascii")
        runner_source = Path(__file__).read_text(encoding="utf-8")
        expression = f"print(json.dumps(remote_launch({args.name!r}, {input_text!r}, {args.checkpoint!r}, {runner_source!r})))"
        print(call(args.host, args.private, expression, f"launch-{args.name}").strip())
    else:
        recover_files(args.host, args.private, args.name, args.destination, args.files)


if __name__ == "__main__":
    main()
