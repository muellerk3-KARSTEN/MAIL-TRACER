import sys
from pathlib import Path

W = Path(__file__).resolve().parent
sys.path[:0] = [str(W.parent), str(W), str(W / "referenz")]
