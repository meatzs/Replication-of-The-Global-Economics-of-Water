"""Run the entire PS3 analysis from any working directory."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data' / 'water.dta'
OUT = ROOT / 'results'

def main():
    if not DATA.is_file():
        raise FileNotFoundError(f'Missing {DATA}; see README.md for the original data source.')
    OUT.mkdir(exist_ok=True)
    commands = [
        ['replication.py', '--data', DATA, '--out', OUT],
        ['scarcity_sensitivity.py', '--data', DATA, '--results', OUT, '--out', OUT/'scarcity_sensitivity.csv'],
        ['generate_tables.py', '--results', OUT],
    ]
    for script, *args in commands:
        print(f'Running {script}', flush=True)
        subprocess.run([sys.executable, str(ROOT/'code'/script), *map(str,args)], cwd=ROOT, check=True)
    print(f'Complete. All outputs are in {OUT}', flush=True)

if __name__ == '__main__': main()
