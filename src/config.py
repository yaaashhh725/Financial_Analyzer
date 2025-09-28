import yaml
from pathlib import Path
with open(Path(__file__).parent.parent / "config.yaml") as f:
    CFG = yaml.safe_load(f)