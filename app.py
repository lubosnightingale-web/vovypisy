import asyncio
import io
import json
import os
import re
import zipfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

app = Flask(__name__)
TIMEOUT_MS = 30_000


def sanitize(name: str) -> str:
    return re.sub(r'[\\/*?:"<>|]', "_", name).strip()


async def save_pdf_bytes(page) -> bytes:
    return await page.pdf(
        format="A4",
        print_background=True,
        margin={"top": "10mm", "bottom": "10mm", "left": "10mm", "right": "10mm"},
    )


async def fetch_orsr(page, nazov: str, ico: str) -> tuple[str, bytes | None, str]:
    label = sanitize(nazov or ico)
    filename = f"{label}_orsr.pdf"
    try:
        if ico:
            url = f"https://www.orsr.sk/hladaj_ico.asp?ICO={ico}&SID=0"
        else:
            url = f"https://www.orsr.sk/hladaj_subjekt.asp?OBMENO={nazov}&SID=0"

        await page.goto(url, timeout=TIMEOUT_MS, wait_until="domcontentloaded")
        await page.wait_for_load_state("networkidle", timeout=TIMEOUT_MS)

        vypis_link = page.locator("a:has-text('výpis'), a:has-text('Výpis')").first
        if await vypis_link.count() > 0:
            await vypis_link.click()
            await page.wait_for_load_state("networkidle", timeout=TIMEOUT_MS)

        pdf_bytes = await save_pdf_bytes(page)
        return filename, pdf_bytes, "ok"
    except PlaywrightTimeout:
        return filename, None, "timeout"
    except Exception as e:
        return filename, None, str(e)


async def fetch_finstat(page, nazov: str, ico: str) -> tuple[str, bytes | None, str]:
    label = sanitize(nazov or ico)
    filename = f"{label}_finstat.pdf"
    try:
        if ico:
            url = f"https://finstat.sk/{ico}"
        else:
            url = f"https://finstat.sk/databaza-firiem-organizacii?search={nazov}"

        await page.goto(url, timeout=TIMEOUT_MS, wait_until="domcontentloaded")
        await page.wait_for_load_state("networkidle", timeout=TIMEOUT_MS)

        first_result = page.locator("table.result a").first
        if await first_result.count() > 0:
            await first_result.click()
            await page.wait_for_load_state("networkidle", timeout=TIMEOUT_MS)

        pdf_bytes = await save_pdf_bytes(page)
        return filename, pdf_bytes, "ok"
    except PlaywrightTimeout:
        return filename, None, "timeout"
    except Exception as e:
        return filename, None, str(e)


async def run_scraper(companies: list[dict], sources: list[str]) -> tuple[bytes, list[dict]]:
    results = []
    pdf_files = {}

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 900}, locale="sk-SK")
        page = await context.new_page()

        for company in companies:
            nazov = company.get("nazov", "").strip()
            ico = company.get("ico", "").strip()
            company_results = {"nazov": nazov, "ico": ico, "files": []}

            if "orsr" in sources:
                fname, data, status = await fetch_orsr(page, nazov, ico)
                if data:
                    pdf_files[fname] = data
                company_results["files"].append({"source": "ORSR", "file": fname, "status": status})
                await asyncio.sleep(1.5)

            if "finstat" in sources:
                fname, data, status = await fetch_finstat(page, nazov, ico)
                if data:
                    pdf_files[fname] = data
                company_results["files"].append({"source": "Finstat", "file": fname, "status": status})
                await asyncio.sleep(1.5)

            results.append(company_results)

        await browser.close()

    # Build ZIP
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname, data in pdf_files.items():
            zf.writestr(fname, data)
    zip_buffer.seek(0)

    return zip_buffer.read(), results


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/download", methods=["POST"])
def download():
    data = request.get_json()
    companies = data.get("companies", [])
    sources = data.get("sources", ["orsr", "finstat"])

    if not companies:
        return jsonify({"error": "Žiadne firmy"}), 400

    try:
        zip_bytes, results = asyncio.run(run_scraper(companies, sources))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    zip_buffer = io.BytesIO(zip_bytes)
    return send_file(
        zip_buffer,
        mimetype="application/zip",
        as_attachment=True,
        download_name="vypisy.zip",
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
