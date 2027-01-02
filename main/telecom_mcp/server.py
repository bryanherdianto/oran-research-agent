import os
import re
import sys
import requests
import arxiv
from pyalex import Publishers, Works
from bs4 import BeautifulSoup
from urllib.parse import quote, urljoin
import logging
import zipfile
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from mcp.server.mcpserver import MCPServer


# Initialize MCP Server
mcp = MCPServer("Telecom-Crawler-Server")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

OAI_API_URL = (
    "https://gitlab.eurecom.fr/api/v4/projects/oai%2Fopenairinterface5g/repository"
)

# SHARED DATA DIRECTORY (Relative to this file: ../rag/data)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SHARED_DATA_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "rag", "data"))


def download_file(url, save_dir, filename=None):
    """Helper to download a file from a URL to a local directory."""
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)

    local_filename = filename if filename else url.split("/")[-1]
    # Remove fragments or query params from filename
    local_filename = local_filename.split("?")[0].split("#")[0]

    # Use os.path.join for cross-platform path handling
    local_path = os.path.normpath(os.path.join(save_dir, local_filename))

    # Skip if already exists
    if os.path.exists(local_path):
        logger.info(f"Skipping {local_filename} (already exists)")
        return local_path

    try:
        logger.info(f"Downloading: {url}")
        with requests.get(url, headers=HEADERS, stream=True, timeout=30) as r:
            r.raise_for_status()
            with open(local_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        logger.info(f"Saved to {local_path}")
        return local_path
    except Exception as e:
        logger.error(f"Failed to download {url}: {e}")
        return None


def titled_filename(prefix, title, suffix=".pdf"):
    """Builds a filename with the full title, minus characters that are unsafe in paths."""
    title = re.sub(r'[<>:"/\\|?*#\x00-\x1f]+', "-", title)
    title = " ".join(title.split())
    # Filenames are limited to 255 bytes, which only extremely long titles reach
    title = title.encode()[:200].decode(errors="ignore").strip()
    return f"{prefix}_{title}{suffix}"


def remote_suffix(url):
    """Returns the file type a download link announces, without downloading the file."""
    with requests.get(url, headers=HEADERS, stream=True, timeout=30) as r:
        r.raise_for_status()
        header = r.headers.get("Content-Disposition", "")
    match = re.search(r'filename="?[^;"]+(\.\w+)"?(;|$)', header)
    return match.group(1).lower() if match else ".pdf"


def find_publisher_id(name):
    """OpenAlex filters papers by publisher ID, so this looks up the ID for a name."""
    matches = Publishers().search(name).get()
    if not matches:
        return None
    # "IEEE" also matches its societies. The last ID in a lineage is the parent publisher.
    largest = max(matches, key=lambda publisher: publisher["works_count"])
    return largest["lineage"][-1].split("/")[-1]


def require_all_words(query):
    """ArXiv matches any word by default, which returns unrelated papers."""
    if re.search(r"\b(AND|OR|ANDNOT)\b|\w:|\"", query):
        return query  # Already uses ArXiv's query syntax
    return " AND ".join(f"all:{word}" for word in re.findall(r"[\w.-]+", query))


@mcp.tool()
def fetch_arxiv_papers(
    query: str = "O-RAN",
    max_results: int = 2,
    latest: bool = False,
    save_dir: str = None,
):
    """
    Fetches papers from ArXiv using the official API, best match first.
    Use 2 to 4 specific keywords: a paper must contain all of them.
    Set latest to true only if the user asks for the latest or newest papers.
    """
    if save_dir is None:
        save_dir = os.path.join(SHARED_DATA_DIR, "arxiv")

    try:
        logger.info(f"--- Fetching ArXiv papers for query: '{query}' ---")

        # Construct client
        client = arxiv.Client()
        search = arxiv.Search(
            query=require_all_words(query),
            max_results=max_results,
            sort_by=(
                arxiv.SortCriterion.SubmittedDate
                if latest
                else arxiv.SortCriterion.Relevance
            ),
        )

        results = list(client.results(search))
        if not results:
            return "No ArXiv papers contain all of these words. Try fewer keywords."

        downloaded_files = []
        for result in results:
            filename = titled_filename(result.entry_id.split("/")[-1], result.title)

            path = download_file(result.pdf_url, save_dir, filename)
            if path:
                downloaded_files.append(path)

        return downloaded_files
    except Exception as e:
        logger.error(f"ArXiv Error: {e}")
        return f"Error while fetching ArXiv papers: {str(e)}"


def parse_spec_number(series, spec_number):
    """Reads "401", "38.401", "TS 38.401" or "101-1" as (series, number, part)."""
    match = re.search(r"(?:(\d{2})\.?)?(\d{3})(?:-(\d+))?$", str(spec_number).strip())
    if not match:
        return None
    series_match = re.search(r"\d{2}", str(series))
    spec_series = match.group(1) or (series_match and series_match.group())
    return (spec_series, match.group(2), match.group(3)) if spec_series else None


@mcp.tool()
def fetch_3gpp_spec(
    series="38", spec_number="331", release="Rel-18", save_dir: str = None
):
    """
    Browses the 3GPP FTP/HTTP directory for a specific Series and Spec.
    Downloads the ZIP and automatically extracts it for LLM analysis.
    Some specs have parts. Include the part in spec_number, for example "101-1".
    """
    if save_dir is None:
        save_dir = os.path.join(SHARED_DATA_DIR, "3gpp")

    spec = parse_spec_number(series, spec_number)
    if spec is None:
        return f"{spec_number} isn't a 3GPP spec number. Use a number such as 38.401."
    series, number, part = spec
    spec_name = f"TS {series}.{number}"

    release_match = re.search(r"\d+", str(release))
    if not release_match:
        return f"{release} isn't a 3GPP release. Use a release such as Rel-18."
    release = f"Rel-{release_match.group()}"

    logger.info(f"--- Fetching 3GPP {spec_name} part {part} ({release}) ---")

    # 3GPP file server structure
    base_url = f"https://www.3gpp.org/ftp/Specs/latest/{release}/{series}_series/"

    try:
        # Step 1: Check if the series directory exists
        response = requests.get(base_url, headers=HEADERS, timeout=15)
        if response.status_code != 200:
            logger.error(f"Could not access 3GPP Series URL: {base_url}")
            return (
                f"3GPP has no {series} series for {release}, or its server is "
                f"unavailable (HTTP {response.status_code})."
            )

        # Step 2: Find the specific spec folder
        soup = BeautifulSoup(response.text, "html.parser")
        links = soup.find_all("a")

        # Filenames look like 38401-i70.zip, or 38101-1-if0.zip for part 1 of a spec
        files_by_part = {}
        pattern = re.compile(rf"{series}{number}(?:-(\d+))?-[0-9a-z]+\.zip")

        for link in links:
            href = (link.get("href") or "").strip()
            match = pattern.fullmatch(href.split("/")[-1].lower())
            if match:
                file_url = urljoin(base_url, href)
                files_by_part.setdefault(match.group(1), []).append(file_url)

        if part is None and files_by_part and None not in files_by_part:
            parts = sorted(files_by_part, key=int)
            if len(parts) > 1:
                names = ", ".join(f"{series}.{number}-{p}" for p in parts)
                return (
                    f"Nothing was downloaded: {spec_name} has several parts in {release}: "
                    f"{names}. Fetch the part that the question is about. "
                    "If that isn't clear, ask the user which part they want."
                )
            part = parts[0]

        matching_files = files_by_part.get(part)
        if matching_files:
            # Sort to get the latest version (e.g. i20 > i10)
            latest_url = max(matching_files)
            logger.info(f"Found latest version: {latest_url}")

            zip_path = download_file(latest_url, save_dir)
            if not zip_path or not zip_path.endswith(".zip"):
                return [zip_path] if zip_path else []

            # Step 3: Automatically extract the ZIP content
            logger.info(f"Extracting {zip_path}...")
            extracted_files = []
            try:
                with zipfile.ZipFile(zip_path, "r") as zip_ref:
                    zip_ref.extractall(save_dir)
                    for file_info in zip_ref.infolist():
                        extracted_path = os.path.join(save_dir, file_info.filename)
                        extracted_files.append(extracted_path)

                logger.info(f"Extracted files for LLM: {extracted_files}")

                # Delete the ZIP file after successful extraction to save space
                try:
                    os.remove(zip_path)
                    logger.info(f"Deleted source zip: {zip_path}")
                except Exception as del_err:
                    logger.warning(f"Could not delete zip file: {del_err}")

                return extracted_files
            except Exception as unzip_err:
                logger.error(f"Unzip failed: {unzip_err}")
                return [zip_path]
        else:
            wanted = f"{spec_name}-{part}" if part else spec_name
            logger.warning(f"No document found for {wanted} in {release}")
            return f"{wanted} isn't in {release}. Check the number, or try another release."

    except Exception as e:
        logger.error(f"Error scraping 3GPP: {e}")
        return f"Error while fetching 3GPP specs: {str(e)}"


@mcp.tool()
def fetch_oran_specs(query: str = None, max_results: int = 2, save_dir: str = None):
    """
    Uses Selenium to scrape O-RAN Alliance specifications from the portal.
    Supports filtering by workgroup or spec name (e.g., 'WG1', 'A1', 'Slicing').
    """
    if save_dir is None:
        save_dir = os.path.join(SHARED_DATA_DIR, "oran")

    # Force max_results to be an integer
    try:
        max_results = int(max_results)
    except (ValueError, TypeError):
        max_results = 2

    abs_save_dir = os.path.abspath(save_dir)
    if not os.path.exists(abs_save_dir):
        os.makedirs(abs_save_dir)

    logger.info(f"--- Fetching O-RAN Specs (Query: {query}) via Selenium ---")

    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_experimental_option(
        "prefs",
        {
            "download.default_directory": abs_save_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "plugins.always_open_pdf_externally": True,
            "profile.default_content_setting_values.automatic_downloads": 1,
        },
    )

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)

    downloaded = []

    try:
        # Step 1: Browse the new O-RAN specifications portal
        url = "https://specifications.o-ran.org/specifications"
        driver.get(url)

        # Wait for the specifications table to load (it can be slow)
        WebDriverWait(driver, 40).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "table tbody tr"))
        )

        # Small sleep to allow JS to finish rendering the table cells
        time.sleep(5)

        # Iterating through rows to extract the spec name and its matching download link
        rows = driver.find_elements(By.CSS_SELECTOR, "table tbody tr")

        count = 0
        processed_keys = set()

        for row in rows:
            if count >= max_results:
                break

            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) < 3:
                continue

            # The first cell holds the title, then the spec ID, which includes the version
            title, _, spec_id = cells[0].text.strip().partition("\n")
            spec_id = spec_id.strip() or title

            if spec_id in processed_keys:
                continue
            processed_keys.add(spec_id)

            # Extract full text of the row to check against the query
            row_text = row.text.lower()

            # Split query into words to match more flexibly
            query_words = query.lower().split() if query else []
            match = True
            for word in query_words:
                if word not in row_text:
                    match = False
                    break

            if query and not match:
                continue

            # Check if file already exists in directory to avoid redundant downloads
            found_locally = False
            for existing_file in os.listdir(abs_save_dir):
                if spec_id.lower() in existing_file.lower():
                    logger.info(
                        f"O-RAN Spec {spec_id} already exists: {existing_file}"
                    )
                    local_path = os.path.join(abs_save_dir, existing_file)
                    downloaded.append(local_path)
                    count += 1
                    found_locally = True
                    break

            if found_locally:
                continue

            # Find the download link in this specific row
            try:
                download_link = row.find_element(By.TAG_NAME, "a")
                file_url = download_link.get_attribute("href")

                # If it's a direct URL, we can use requests (faster, safer, handles existing files)
                if file_url and (file_url.startswith("http") or "/api/" in file_url):
                    full_url = urljoin(driver.current_url, file_url)
                    suffix = remote_suffix(full_url)
                    if suffix == ".zip":
                        logger.info(f"Skipping {spec_id}: ZIP files can't be indexed")
                        continue
                    filename = titled_filename(spec_id, title, suffix)
                    path = download_file(full_url, abs_save_dir, filename)
                    if path:
                        downloaded.append(path)
                        count += 1
                        continue

                # Fallback to Selenium click if we must (e.g. no direct href)
                # Snapshot directory to detect the new file
                files_before = set(os.listdir(abs_save_dir))

                # Use Javascript click to avoid element intercept issues
                driver.execute_script("arguments[0].click();", download_link)

                # Wait for download to complete (monitor for new files)
                downloaded_path = None
                for _ in range(45):  # Increased timeout for slow O-RAN portal
                    time.sleep(1)
                    files_after = set(os.listdir(abs_save_dir))
                    new_files = files_after - files_before
                    if new_files:
                        candidate = list(new_files)[0]
                        # Wait until the temporary download file disappears
                        if not candidate.endswith((".crdownload", ".tmp", ".part")):
                            downloaded_path = os.path.join(abs_save_dir, candidate)
                            break

                if downloaded_path:
                    logger.info(
                        f"Downloaded O-RAN Spec via Selenium: {downloaded_path}"
                    )
                    downloaded.append(downloaded_path)
                    count += 1
            except Exception as e:
                logger.error(f"Failed to click or download: {e}")
                continue

        if not downloaded:
            logger.warning(
                "No O-RAN documents found. The portal structure might have changed."
            )
            return "No O-RAN specifications found for the given query. The site structure might have changed or none match the query."

    except Exception as e:
        logger.error(f"Selenium error during O-RAN crawl: {e}")
        return f"Error during O-RAN crawling: {str(e)}"
    finally:
        driver.quit()

    return downloaded


def list_oai_docs():
    """Returns the path of every Markdown and PDF file in the OAI documentation."""
    params = {"path": "doc", "ref": "develop", "per_page": 100, "recursive": True}
    paths = []
    page = "1"
    while page:
        response = requests.get(
            f"{OAI_API_URL}/tree", params={**params, "page": page}, timeout=15
        )
        response.raise_for_status()
        paths += [f["path"] for f in response.json() if f["type"] == "blob"]
        page = response.headers.get("X-Next-Page")
    return [path for path in paths if path.lower().endswith((".md", ".pdf"))]


def rank_paths(query, paths):
    """Returns the paths that match the query's words, best match first."""

    def words(text):
        return set(re.findall(r"[a-z0-9]+", text.lower()))

    def matches(word, path):
        # "F1" finds "F1AP-lib.md", and "tutorials" finds "handover-tutorial.md"
        return any(
            part.startswith(word) or (len(part) > 3 and word.startswith(part))
            for part in words(path.removeprefix("doc/"))
        )

    scores = dict.fromkeys(paths, 0)
    for word in words(query):
        found = [path for path in paths if matches(word, path)]
        for path in found:
            # A word that few files share says more about what is wanted
            scores[path] += 1 / len(found)

    best = max(scores.values(), default=0)
    ranked = sorted(paths, key=lambda path: -scores[path])
    # Leave out files that only share a common word with the query
    return [path for path in ranked if scores[path] > 0 and scores[path] >= best / 2]


@mcp.tool()
def fetch_oai_docs(query: str = None, max_results: int = 2, save_dir: str = None):
    """
    Crawls OpenAirInterface (OAI) GitLab for documentation using the REST API.
    Finds files by the words in their name (e.g., 'F1 design', 'handover', 'sidelink').
    """
    if save_dir is None:
        save_dir = os.path.join(SHARED_DATA_DIR, "oai")

    # Ensure max_results is an integer
    try:
        max_results = int(max_results)
    except (ValueError, TypeError):
        max_results = 2

    logger.info(f"--- Fetching OAI Documentation (Query: {query}) via GitLab API ---")

    try:
        paths = list_oai_docs()
        matching = rank_paths(query or "", paths)
        if not matching:
            names = ", ".join(path.removeprefix("doc/") for path in paths)
            return f"No OAI document has a name matching '{query}'. Search for one of: {names}"

        downloaded = []
        for file_path in matching[:max_results]:
            raw_url = f"{OAI_API_URL}/files/{quote(file_path, safe='')}/raw?ref=develop"
            folder, _, filename = file_path.rpartition("/")
            if filename.lower() == "readme.md":
                # Several folders have one, so the folder name tells them apart
                filename = f"{folder.split('/')[-1]}-{filename}"
            path = download_file(raw_url, save_dir, filename)
            if path:
                downloaded.append(path)

        return downloaded

    except Exception as e:
        logger.error(f"Error crawling OAI GitLab: {e}")
        return f"Error while fetching OAI documents: {str(e)}"


@mcp.tool()
def fetch_openalex_papers(
    query: str, organization: str = None, max_results: int = 2, save_dir: str = None
):
    """
    Uses OpenAlex API to find Open Access versions of papers (IEEE/ACM).
    Set organization only to limit the search to one publisher, such as "IEEE".
    """
    if save_dir is None:
        save_dir = os.path.join(SHARED_DATA_DIR, "openalex")

    # Ensure max_results is an integer
    try:
        max_results = int(max_results)
    except (ValueError, TypeError):
        max_results = 2

    logger.info(
        f"--- Fetching {organization if organization else ''} papers for '{query}' via OpenAlex ---"
    )

    downloaded = []

    try:
        # Build query
        works_query = Works().search(query).filter(is_oa=True)
        if organization:
            publisher_id = find_publisher_id(organization)
            if publisher_id is None:
                return f"No publisher called {organization} found. Search again without organization."
            works_query = works_query.filter(
                primary_location={"source": {"publisher_lineage": publisher_id}}
            )

        # Some papers have no PDF or refuse downloads, so keep going until there are enough
        for work in works_query.get():
            if len(downloaded) >= max_results:
                break
            oa_url = (work.get("best_oa_location") or {}).get("pdf_url")
            if oa_url:
                # Skip MDPI links as they often block automated downloads with 403 Forbidden
                if "mdpi.com" in oa_url.lower():
                    logger.info(f"Skipping MDPI paper to avoid 403 Forbidden: {oa_url}")
                    continue

                filename = titled_filename(
                    "openalex", work.get("display_name") or "paper"
                )
                path = download_file(oa_url, save_dir, filename)
                if path:
                    downloaded.append(path)

        return downloaded

    except Exception as e:
        logger.error(f"OpenAlex error: {e}")
        return f"Error while fetching OpenAlex papers: {str(e)}"


if __name__ == "__main__":
    mcp.run()
