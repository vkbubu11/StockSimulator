"""Run from ios/. Check the extension's metadata and archive totals."""
import json
import plistlib
from pathlib import Path

history = json.loads(Path('History.json').read_text())
summary = json.loads(Path('Summary.json').read_text())
assert len(summary) == 4
for strategy, row in summary.items():
    source = history['main-' + strategy]
    end = source['days'][-1]
    assert row == dict(date=end['date'], equity=end['equity'], count=len(source['trades']))
info = plistlib.loads(Path('StockSummary.plist').read_bytes())
assert info['NSExtension']['NSExtensionPointIdentifier'] == 'com.apple.widgetkit-extension'
print('Widget metadata and four archived summaries OK')
