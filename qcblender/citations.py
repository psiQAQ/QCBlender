"""Evidence-led citation checklist and bibliography serialization.

Only current Dataset provenance is inspected. Installed packages, available UI
buttons and neighboring files are not evidence that a method was used.
"""
from copy import deepcopy
import json
from pathlib import Path
import re


def citation_registry():
    return json.loads(Path(__file__).with_name("citations_registry.json").read_text(encoding="utf-8"))


def citation_checklist(datasets):
    """Collect verified/candidate/unmapped records from actual Dataset evidence.

    ``verified`` means that both usage mapping and a primary bibliography record
    have evidence. It does not certify scientific correctness or completeness.
    ``candidate`` needs user verification; such entries are excluded from the
    default BibTeX/RIS. Unknown methods and actual but unmapped parsers stay in
    the checklist rather than receiving a fabricated DOI.
    """
    if hasattr(datasets, "metadata"):
        datasets = [datasets]
    registry = citation_registry()
    records, unmapped = {}, []

    def add(key, reason, evidence, usage="verified", note=""):
        entry = registry["entries"][key]
        status = "verified" if usage == "verified" and entry["bibliography_status"] == "verified" else "candidate"
        record = records.setdefault(key, dict(id=key, status=status, bibliography=deepcopy(entry), usage_status=usage,
                                               reasons=[], evidence=[], notes=[]))
        if usage == "verified":
            record["usage_status"] = usage
            if entry["bibliography_status"] == "verified":
                record["status"] = "verified"
        if reason not in record["reasons"]:
            record["reasons"].append(reason)
        if evidence and evidence not in record["evidence"]:
            record["evidence"].append(deepcopy(evidence))
        if note and note not in record["notes"]:
            record["notes"].append(note)

    def unknown(kind, value, evidence, reason):
        record = dict(status="unmapped", kind=kind, value=str(value), reason=reason, evidence=deepcopy(evidence))
        if record not in unmapped:
            unmapped.append(record)

    def source_record(source):
        if not isinstance(source, dict):
            return
        identity = {k: source[k] for k in ("filename", "sha256", "format", "parser") if k in source}
        parser = str(source.get("parser", ""))
        fmt = str(source.get("format", ""))
        if "qc-iodata" in parser or re.search(r"\biodata\b", parser):
            add("iodata2021", "Current source parser explicitly records IOData use", identity,
                note="Local qc-iodata fork version in the parser identity is preserved; the upstream paper does not document every fork change.")
        if "cclib" in parser:
            if re.search(r"\bcclib\s+1\.", parser):
                add("cclib2008", "Current source explicitly records a cclib 1.x parser", identity)
            else:
                unknown("parser", parser, identity, "Check version-specific cclib citation; the reviewed entry is for pre-2.0 versions")
        if fmt in ("gaussian-fchk", "gaussian-log"):
            add("gaussian16", "Gaussian-format source is present", identity, "candidate",
                "Verify the actual producer/revision and original output citation; a format label alone does not prove Gaussian 16.")
        if "Multiwfn" in fmt:
            add("multiwfn2012", "Imported source explicitly identifies Multiwfn quantitative output", identity)
            add("multiwfn2024", "Multiwfn source present; verify the update reference against its version/banner", identity, "candidate")

    for index, data in enumerate(datasets):
        meta = data.metadata
        top_source = meta.get("source", {})
        source_record(top_source)
        for source in meta.get("sources", []):
            source_record(source)
        method = meta.get("method")
        if method:
            unknown("electronic_method", method, top_source, "Confirm method-specific references from the originating QM output; no universal citation is inferred")
        if meta.get("basis_name"):
            unknown("basis_set", meta["basis_name"], top_source, "Verify basis-family, polarization/diffuse functions and any ECP references from the original calculation")
        if meta.get("program") == "ORCA" or str(top_source.get("format", "")).startswith("orca-"):
            add("orca2012", "Source explicitly identifies ORCA output", top_source)
            version = str(meta.get("program_version", ""))
            if version.startswith("6."):
                add("orca6", "Source explicitly records ORCA " + version, top_source)
            else:
                unknown("program_version", "ORCA " + (version or "unknown"), top_source,
                        "Version-specific citation not mapped here; inspect original output suggestions")
        for field in meta.get("fields", []):
            if field.get("backend"):
                identity = dict(source=top_source, quantity=field.get("quantity"), backend=field["backend"])
                if str(field["backend"]).startswith("qc-gbasis "):
                    add("gbasis2024", "Current evaluated field explicitly records qc-gbasis use", identity,
                        note="The upstream citation is not proof that every local fork modification is covered; retain the recorded backend version.")
                else:
                    unknown("evaluation_backend", field["backend"], identity, "Backend use is explicit; no reliable citation mapping is available")
        analysis = meta.get("analysis", {})
        for key in ("sources",):
            for source in analysis.get(key, []):
                source_record(source)
        for key in ("geometry_source", "color_source"):
            if key in analysis:
                source_record(analysis[key])
        known_kinds = set()
        for table in meta.get("result_sets", []):
            source = table.get("source", top_source)
            source_record(source)
            kind, table_method = table.get("kind"), table.get("method", "")
            known_kinds.add(kind)
            evidence = dict(dataset=index, result_set_id=table.get("id"), source=source, method=table_method)
            if kind in ("fmo_global", "fmo_local"):
                add("hardness1983", "Computed frozen-frontier global descriptors", evidence,
                    note="Implemented convention is eta=I-A and S=1/eta; do not silently substitute a half-gap convention.")
                add("electrophilicity1999", "Computed electrophilicity omega with an explicit convention", evidence)
                add("koopmans1934", "Frozen-frontier energy approximation is explicitly computed", evidence,
                    usage="verified" if meta.get("fmo", meta.get("analysis", {})).get("global_status", {}).get("canonical_evidence", {}).get("method") == "RHF" else "candidate",
                    note="Koopmans removal-energy context; virtual affinities remain an explicit approximation, and Kohn-Sham extensions require separate verification.")
                if kind == "fmo_local":
                    add("dual2005", "Computed Delta f=f+ minus f-", evidence,
                        note="Local values use Hirshfeld frontier composition, not N+/-1 finite-difference densities.")
                    add("hirshfeld1977", "Local descriptors explicitly use Hirshfeld composition", evidence)
            elif kind == "orbital_composition" and table_method.startswith("Hirshfeld"):
                add("hirshfeld1977", "Imported Hirshfeld orbital composition", evidence)
            elif kind == "atomic_property":
                if table_method == "Hirshfeld":
                    add("hirshfeld1977", "Imported Hirshfeld atomic charges", evidence)
                elif table_method == "ADCH":
                    add("adch2012", "Imported ADCH atomic charges", evidence)
                else:
                    unknown("atomic_property", table_method, evidence, "Property-specific bibliography not mapped; explicit method name alone is not a citation")
            elif kind == "bond_order":
                mapping = {"Mayer": "mayer1983", "Fuzzy": "fuzzy2004", "Wiberg-Lowdin": "wiberg1968"}
                if table_method in mapping:
                    add(mapping[table_method], "Imported static " + table_method + " bond orders", evidence,
                        usage="candidate" if table_method == "Wiberg-Lowdin" else "verified",
                        note="Historical Wiberg index reference; verify the explicit Lowdin-orthogonalized implementation separately." if table_method == "Wiberg-Lowdin" else "")
                else:
                    unknown("bond_order", table_method, evidence, "No verified mapping for this static bond-order method")
            elif kind in ("igmh_integrals", "igmh_atoms", "igmh_pairs"):
                add("igmh2022", "Imported explicit IGMH quantitative results", evidence)
            elif kind in ("esp_summary", "surface_regions", "surface_distribution"):
                add("surface2012", "Imported Multiwfn quantitative surface results", evidence)
            elif kind == "bader":
                add("bader1990", "Imported explicitly named QTAIM/Bader basin integrals", evidence,
                    note="Theory reference only. Verify the separately declared external numerical integration method and convergence evidence.")
                unknown("numerical_solver", "External Bader basin integration", evidence, "Theory citation does not identify or validate the actual numerical basin algorithm")
            elif kind == "surface_samples":
                add("surface2012", "Imported mapped surface vertices", evidence)
            else:
                unknown("result_set", str(kind), evidence, "No method-specific mapping in this reviewed registry")
        kind = analysis.get("kind")
        if kind == "RDG":
            add("nci2010", "Imported actual-density RDG/NCI field pair", dict(source=top_source, analysis=kind))
        elif kind == "ALIE":
            add("alie1990", "Imported external ALIE fields", dict(source=top_source, analysis=kind))
            add("surface2012", "Imported ALIE mapped-density surface fields", dict(source=top_source, analysis=kind))
        elif kind == "IGMH" and not any(k and k.startswith("igmh_") for k in known_kinds):
            add("igmh2022", "Imported explicitly declared IGMH field pair", dict(source=top_source, analysis=kind))
        elif kind and kind not in ("FMO", "RDG", "ALIE", "IGMH") and not known_kinds:
            unknown("analysis", kind, top_source, "Verify analysis-specific references in the original source")
    return dict(schema=1, registry_checked_date=registry["checked_date"], scope=registry["scope"],
                status_definition=dict(verified="Usage evidence and primary bibliography metadata checked; not scientific acceptance",
                    candidate="Usage or bibliography mapping requires verification", unmapped="Actual evidence has no reliable mapping"),
                entries=[records[key] for key in sorted(records)], unmapped=unmapped,
                completeness="Not claimed; original QM methods, basis sets, algorithms, software revisions and source citation instructions need final review")


def _line(value):
    return " ".join(str(value).splitlines())


def _bib(value):
    text = _line(value)
    return "".join({"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "%": r"\%", "&": r"\&", "#": r"\#", "_": r"\_"}.get(c, c) for c in text)


def citation_bundle(checklist, *, include_candidates=False):
    """Return filename->text for local data_export integration; perform no writes."""
    selected = [entry for entry in checklist["entries"] if entry["status"] == "verified" or include_candidates]
    bibtex, ris = [], []
    for entry in selected:
        record = entry["bibliography"]
        fields = dict(title=record["title"], author=" and ".join(record["authors"]), year=record["year"])
        fields.update({key: record[key] for key in ("journal", "volume", "pages", "publisher", "doi", "url") if record.get(key)})
        fields["note"] = "Checklist status: " + entry["status"] + ". " + "; ".join(entry["notes"])
        bibtex.append("@" + record.get("type", "article") + "{" + entry["id"] + ",\n" +
                      ",\n".join("  " + key + " = {" + _bib(value) + "}" for key, value in fields.items()) + "\n}\n")
        tags = [("TY", {"article": "JOUR", "book": "BOOK"}.get(record.get("type"), "GEN")), ("ID", entry["id"]),
                ("TI", record["title"]), *[("AU", author) for author in record["authors"]], ("PY", record["year"])]
        tags.extend((tag, record[key]) for key, tag in [("journal", "JO"), ("volume", "VL"), ("publisher", "PB"), ("doi", "DO"), ("url", "UR")] if record.get(key))
        if record.get("pages"):
            first, _, last = record["pages"].partition("-")
            tags.append(("SP", first))
            if last:
                tags.append(("EP", last))
        tags.append(("N1", fields["note"]))
        ris.append("\n".join(tag + "  - " + _line(value) for tag, value in tags) + "\nER  -\n")
    text = ["Citation evidence checklist", "Registry checked: " + checklist["registry_checked_date"], checklist["completeness"],
            "Bibliography export includes " + ("verified and candidate records (candidate status retained)." if include_candidates else "verified records only; candidate/unmapped remain below.")]
    for entry in checklist["entries"]:
        record = entry["bibliography"]
        text.append(f"\n[{entry['status']}] {entry['id']}: {record['title']} ({record['year']})")
        text.extend("  " + reason for reason in entry["reasons"])
        text.append("  Check: " + record["verification"])
        text.extend("  Note: " + note for note in entry["notes"])
        text.append("  Source: " + record["url"])
    for entry in checklist["unmapped"]:
        text.append(f"\n[unmapped] {entry['kind']}: {entry['value']} - {entry['reason']}")
    return {"citations-checklist.json": json.dumps(checklist, ensure_ascii=False, indent=2) + "\n",
            "citations-checklist.txt": "\n".join(text) + "\n", "references.bib": "\n".join(bibtex), "references.ris": "\n".join(ris)}
