from pathlib import Path
import logging
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return yaml.safe_load((ROOT / 'config' / f'{name}.yaml').read_text(encoding='utf8'))


APP, TIME, MAP = map(load, ('app', 'timing', 'mapping'))
PARTS = tuple(MAP['parts'])


def setup_log():
    cfg = APP['logging']
    path = ROOT / cfg['file']
    path.parent.mkdir(parents=True, exist_ok=True)
    handlers = [logging.FileHandler(path, encoding='utf8')]
    if cfg['console']:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=cfg['level'], handlers=handlers,
                        format='%(asctime)s %(levelname)s %(threadName)s %(message)s')
