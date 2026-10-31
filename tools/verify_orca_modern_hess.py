"""Compare every native 6.1 fixture value using an independent block decoder."""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(root), str(args.site)]
    import numpy as np
    from qcblender.readers import read_source

    base = root / 'validation/shared/data/public/orca-v1'
    hess, out = base / 'orca6.1-pentane.hess', base / 'orca6.1-pentane.out'
    text = hess.read_text()
    def section(name):
        return text.split('$' + name + '\n', 1)[1].split('$', 1)[0].split('#', 1)[0].strip().splitlines()
    def matrix(name):
        rows = section(name)
        size = int(rows[0].split()[0])
        blocks = []
        cursor = 1
        while cursor < len(rows):
            heading = rows[cursor].split()
            assert [int(x) for x in heading] == list(range(sum(b.shape[1] for b in blocks), sum(b.shape[1] for b in blocks) + len(heading)))
            block = rows[cursor + 1:cursor + 1 + size]
            assert [int(line.split()[0]) for line in block] == list(range(size))
            blocks.append(np.array([[float(x) for x in line.split()[1:]] for line in block]))
            cursor += size + 1
        result = np.concatenate(blocks, axis=1)
        assert result.shape == (size, size)
        return result

    data = read_source(hess, companion_path=out)
    reference_hessian = matrix('hessian')
    reference_modes = matrix('normal_modes').T.reshape(51, 17, 3)
    reference_freq = np.array([float(row.split()[1]) for row in section('vibrational_frequencies')[1:]])
    reference_ir = np.array([[float(x) for x in row.split()] for row in section('ir_spectrum')[1:]])
    atoms = [row.split() for row in section('atoms')[1:]]
    np.testing.assert_array_equal(data.arrays['orca_hessian'], reference_hessian)
    np.testing.assert_array_equal(data.arrays['orca_native_modes'], reference_modes)
    np.testing.assert_array_equal(data.arrays['orca_native_frequencies'], reference_freq)
    np.testing.assert_array_equal(data.arrays['atomic_masses'], [float(row[1]) for row in atoms])
    np.testing.assert_array_equal(data.arrays['atomic_numbers'], [6 if row[0] == 'C' else 1 for row in atoms])
    # Independent CODATA-2018 conversion; product uses its existing newer constant.
    np.testing.assert_allclose(data.arrays['positions'], np.array([[float(x) for x in row[2:]] for row in atoms]) * .529177210903, atol=3e-9, rtol=0)
    table = data.metadata['orca_spectra'][0]
    actual_ir = np.array([[row[key] for key in ('frequency', 'eps', 'intensity', 'tx', 'ty', 'tz')] for row in table['rows']])
    np.testing.assert_array_equal(actual_ir, reference_ir)
    np.testing.assert_allclose(reference_hessian, reference_hessian.T, atol=1e-10, rtol=0)
    report = dict(status='Passed', version=data.metadata['program_version'], atoms=17,
                  hessian_values=2601, normal_mode_values=2601, frequencies=51, ir_values=306,
                  source_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (hess, out)},
                  comparison='All native values independently decoded from raw HESS; exact numeric equality except bohr conversion tolerance 3e-9 angstrom (different constants)',
                  hessian_symmetry_max=float(np.max(abs(reference_hessian-reference_hessian.T))),
                  raman='Not Run: no Raman section in this real 6.1.0 pair')
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()

