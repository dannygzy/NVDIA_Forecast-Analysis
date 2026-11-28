"""Build double-click-friendly copies of the deliverables in deliverables/.

docs/index.html loads docs/data.js and links to Markdown files with relative paths, so opening it on
its own (from a download, an email attachment, or GitHub's file view) shows an empty deck. This
script writes copies that open anywhere:

  deliverables/NVDA_Presentation.html             deck with the data inlined (one file)
  deliverables/NVDA_MonteCarlo_Research_Report.html   full report, figures embedded
  deliverables/NVDA_Research_Log.html             research log, figures embedded
  deliverables/NVDA_MonteCarlo_Research_Report.pdf    PDF of the report (needs Chrome or Edge)

It also copies the report, log and PDF into docs/ so the GitHub Pages site
(docs/index.html = the deck) can link to them.

Run from the project root after build_presentation_data.py and reports/render_html.sh:
  python python/build_standalone.py
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables"
REPO_URL = "https://github.com/dannygzy/NVDIA_Forecast-Analysis"
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]


def main():
    OUT.mkdir(exist_ok=True)
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    data = (ROOT / "docs" / "data.js").read_text(encoding="utf-8")
    assert "</script" not in data.lower()
    tag = '<script src="data.js"></script>'
    assert html.count(tag) == 1, "data.js tag not found"
    html = html.replace(tag, "<script>\n" + data + "\n</script>")
    for old, new in [('href="report.html"', 'href="NVDA_MonteCarlo_Research_Report.html"'),
                     ('href="research-log.html"', 'href="NVDA_Research_Log.html"')]:
        html = html.replace(old, new)
    (OUT / "NVDA_Presentation.html").write_text(html, encoding="utf-8")
    shutil.copy2(ROOT / "reports" / "NVDA_MonteCarlo_Research_Report.html", OUT / "NVDA_MonteCarlo_Research_Report.html")
    shutil.copy2(ROOT / "reports" / "RESEARCH_LOG.html", OUT / "NVDA_Research_Log.html")
    print("wrote presentation, report and log HTML to", OUT)

    exe = next((b for b in BROWSERS if Path(b).exists()), None)
    if exe is None:
        print("no Chrome/Edge found; skipping PDF")
        publish_to_docs()
        return
    pdf = OUT / "NVDA_MonteCarlo_Research_Report.pdf"
    src = (OUT / "NVDA_MonteCarlo_Research_Report.html").as_uri()
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", src], check=True, timeout=180,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"wrote {pdf.name} ({pdf.stat().st_size / 1e6:.1f} MB)")
    publish_to_docs(pdf)


def publish_to_docs(pdf: Path | None = None):
    """GitHub Pages serves only docs/: copy the report, log and PDF next to the deck."""
    docs = ROOT / "docs"
    shutil.copy2(ROOT / "reports" / "NVDA_MonteCarlo_Research_Report.html", docs / "report.html")
    shutil.copy2(ROOT / "reports" / "RESEARCH_LOG.html", docs / "research-log.html")
    if pdf is not None and pdf.exists():
        shutil.copy2(pdf, docs / pdf.name)
    (docs / ".nojekyll").touch()
    print("published report.html, research-log.html and the PDF to docs/ (GitHub Pages)")


if __name__ == "__main__":
    main()
