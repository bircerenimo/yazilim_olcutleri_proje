"""Kaydedilmiş CSV'leri çıkarıcıyı kullanmadan bağımsız aritmetikle denetler.

Sınıf metriklerinin Java semantiğine uygunluğunu kanıtlamaz. Toplama,
normalizasyon, kalite formülleri ve TQI ayrıştırmasının tutarlılığını sınar.
"""
import csv
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
PROPS = 'DSC NOH ANA DAM DCC CAM MOA MFA NOP CIS NOM'.split()


def read(rel):
    with (ROOT / rel).open(newline='') as f:
        return list(csv.DictReader(f))


def check_close(actual, expected, label, tol=0.0001):
    if abs(float(actual) - expected) > tol:
        raise AssertionError(f'{label}: {actual} != {expected}')


def independent_quality(n):
    d, h, a, e, c, o, g, i, p, m, x = [n[k] for k in PROPS]
    return {
        'Reusability': -.25*c + .25*o + .5*m + .5*d,
        'Flexibility': .25*e - .25*c + .5*g + .5*p,
        'Understandability': -.33*(a+c+p+x+d) + .33*(e+o),
        'Functionality': .12*o + .22*(p+m+d+h),
        'Extendibility': .5*a - .5*c + .5*i + .5*p,
        'Effectiveness': .2*(a+e+g+i+p),
    }


def main():
    raw = read('results/design_properties.csv')
    norm = read('results/design_properties_normalized.csv')
    qual = read('results/quality_attributes.csv')
    contrib = read('results/tqi_contributions.csv')
    summary = read('results/version_summary.csv')
    baseline = {k: float(raw[0][k]) for k in PROPS}
    output = []
    for r, nd, q, co, su in zip(raw, norm, qual, contrib, summary):
        v = r['version']
        assert all(row['version'] == v for row in [nd, q, co, su])
        classes = read(f'data/metrics/ours/{v}.csv')
        assert len(classes) == len({c['fqn'] for c in classes})
        assert len(classes) == int(float(r['DSC'])) == int(su['types'])
        assert int(su['parse_errors']) == 0
        noh = sum(int(c['n_supertypes']) == 0 and int(c['n_children']) > 0 for c in classes)
        check_close(r['NOH'], noh, f'{v}/NOH', 1e-6)
        for k in PROPS[2:]:
            vals = [float(c[k.lower()]) for c in classes if c[k.lower()] != '']
            check_close(r[k], mean(vals) if vals else 0, f'{v}/{k} aggregate', 1e-6)
        n = {k: float(r[k])/baseline[k] for k in PROPS}
        for k in PROPS:
            check_close(nd[k], n[k], f'{v}/{k} normalized')
        calculated = independent_quality(n)
        tqi = sum(calculated.values())
        for attr, value in calculated.items():
            check_close(q[attr], value, f'{v}/{attr}')
        check_close(q['TQI'], tqi, f'{v}/TQI')
        # Altı formülün katsayı toplamları, elle çıkarılmış bağımsız liste.
        weights = dict(zip(PROPS, [.39,.22,.37,.78,-1.33,.70,.70,.70,1.09,.72,-.33]))
        cs = {k: weights[k]*(n[k]-1) for k in PROPS}
        for k in PROPS:
            check_close(co[k], cs[k], f'{v}/{k} contribution')
        check_close(sum(cs.values()), tqi-4.01, f'{v}/contribution sum')
        check_close(q['TQI_size_neutral'], tqi-cs['DSC']-cs['NOH'], f'{v}/fixed terms')
        output.append({'version':v,'types':len(classes),'TQI':q['TQI'],'arithmetic_checks':'passed'})
    assert len(output) == len(read('data/versions.csv')) == 7
    print(json.dumps({'scope':'saved CSV arithmetic, not Java semantic proof','versions':output},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
