"""Create the two native LaTeX tabular environments from estimated results."""
from pathlib import Path
import argparse
import pandas as pd


def make_table(data, models, terms, digits, headings=None, features=None):
    data = data.set_index(['model', 'term'])
    lines = [r'\begin{tabular}{@{}l' + 'r' * len(models) + r'@{}}', r'\toprule']
    def row(values):
        lines.append(' & '.join(values) + r' \\')
    row(['Interaction'] + (headings or models))
    lines.append(r'\midrule')
    for term in terms:
        coefs, errors = [term], ['']
        for model in models:
            if (model, term) not in data.index:
                coefs.append('---'); errors.append(''); continue
            r = data.loc[(model, term)]
            stars = '***' if r.p < .01 else '**' if r.p < .05 else '*' if r.p < .10 else ''
            coefs.append(f'{r.beta:.{digits}f}' + ('$^{' + stars + '}$' if stars else ''))
            errors.append(f'({r.se:.{digits}f})')
        row(coefs); row(errors)
    lines.append(r'\midrule')
    for feature in (features or []):
        row(feature)
    row(['Country FE'] + ['Yes'] * len(models))
    row(['Industry FE'] + ['Yes'] * len(models))
    row(['Observations'] + [f'{int(data.loc[(m,"Water"),"n"]):,}' for m in models])
    row([r'$R^2$'] + [f'{data.loc[(m,"Water"),"r2"]:.3f}' for m in models])
    lines.extend([r'\bottomrule', r'\end{tabular}'])
    return '\n'.join(lines) + '\n'


def main():
    p = argparse.ArgumentParser(); p.add_argument('--results', type=Path, default=Path(__file__).resolve().parents[1]/'results'); a = p.parse_args()
    terms = ['Water','Capital','Skilled labor','Land']
    rep = pd.read_csv(a.results/'replication_results.csv')
    ext = pd.read_csv(a.results/'extension_results.csv')
    (a.results/'table1_replication.tex').write_text(make_table(rep,['T2(1)','T2(2)','T2(4)','T2(8)','T3(3)','T3(4)'],terms+['Contractability'],3,
        headings=['(1)','(2)','(3)','(4)','(5)','(6)'],
        features=[['Green water','No','No','Yes','Yes','No','Yes'],
                  ['Indirect water use','No','Yes','Yes','Yes','Yes','Yes'],
                  ['Agricultural adjustment','No','No','No','No','Yes','Yes']]))
    (a.results/'table2_extension.tex').write_text(make_table(ext,['0 L/day','50 L/day','100 L/day'],terms,5))

if __name__ == '__main__': main()
