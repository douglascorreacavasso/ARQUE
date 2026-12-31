import argparse
from pathlib import Path
from .ui import launch
def main():
    p=argparse.ArgumentParser(description='ARQUÉ laboratório local')
    p.add_argument('--version',action='version',version='ARQUE P21-P40 0.2.1 candidato');p.add_argument('--db');p.add_argument('--demo',action='store_true');a=p.parse_args()
    launch(a.db or Path.home()/'.arque-r021-candidate'/('demo.sqlite3' if a.demo else 'concepts.sqlite3'),a.demo)
if __name__=='__main__':main()
