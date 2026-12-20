import logging
import os
import time
import urllib3

from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.webdriver import WebDriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.select import Select
from selenium.webdriver.support.ui import WebDriverWait

from utils.OSUtils import OSUtils

urllib3.HTTPConnectionPool.maxsize = 20


class SeleniumUtil:

    @staticmethod
    def is_running_in_docker() -> bool:
        """Detect if we are running inside a Docker container."""
        if os.path.exists('/.dockerenv'):
            return True
        try:
            with open('/proc/1/cgroup', 'r') as f:
                return 'docker' in f.read()
        except (FileNotFoundError, PermissionError):
            return False

    @staticmethod
    def _resolve_chromedriver_path() -> str:
        """Return the chromedriver path — bundled one first, then system-installed."""
        bundled = os.path.realpath('webdriver') + os.sep + OSUtils.get_system() + os.sep + 'chromedriver' + (
            '.exe' if OSUtils.get_system() == 'win32' else '')
        if os.path.isfile(bundled):
            return bundled

        # Fallback: system-installed chromedriver (e.g. in Docker via apt)
        import shutil
        system_driver = shutil.which('chromedriver')
        if system_driver:
            logging.info(f'Using system chromedriver: {system_driver}')
            return system_driver

        raise FileNotFoundError(
            f'chromedriver not found. Tried bundled path: {bundled} and system PATH.'
        )

    @staticmethod
    def _resolve_chrome_binary():
        """Return the chrome binary path, or None to let selenium auto-detect.
        Priority: env PETP_CHROME_BINARY > bundled webdriver/<system>/{chrome-headless-shell,chrome}.
        """
        env_bin = os.environ.get('PETP_CHROME_BINARY')
        if env_bin:
            return env_bin
        base = os.path.realpath('webdriver') + os.sep + OSUtils.get_system() + os.sep
        for name in ('chrome-headless-shell', 'chrome'):
            candidate = base + name + ('.exe' if OSUtils.get_system() == 'win32' else '')
            if os.path.isfile(candidate):
                return candidate
        return None

    @staticmethod
    def get_chrome_keys():
        result = list(filter(lambda k: not k[0].startswith('__'), Keys.__dict__.copy().items()))
        return result

    @staticmethod
    def is_web_driver(chrome) -> bool:
        return isinstance(chrome, WebDriver)

    @staticmethod
    def get_webdriver4_chrome(download_folder=None, page_load_timeout=180, maximize_window=False, browser_lang=None) -> WebDriver:
        wdpath = SeleniumUtil._resolve_chromedriver_path()

        down_path = os.path.join(os.path.realpath('download'), download_folder) \
            if download_folder is not None else os.path.realpath('download')

        OSUtils.create_folder_if_not_existed(down_path)

        logging.info(f'Loading webdriver from: {wdpath}, Download folder: {down_path}')

        options = webdriver.ChromeOptions()

        chrome_bin = SeleniumUtil._resolve_chrome_binary()
        if chrome_bin:
            options.binary_location = chrome_bin

        # Auto-enable headless mode in Docker / headless environments
        if SeleniumUtil.is_running_in_docker() or os.environ.get('PETP_HEADLESS', '').lower() == 'true':
            logging.info('Headless mode enabled (Docker or PETP_HEADLESS=true)')
            # chrome-headless-shell is already headless — passing --headless=new errors.
            is_headless_shell = bool(chrome_bin) and 'headless-shell' in os.path.basename(chrome_bin)
            if not is_headless_shell:
                options.add_argument('--headless=new')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--window-size=1920,1080')
            # Match the UI/Accept-Language locale of a normal desktop browser so
            # headless renders the same localized page as headed mode. Resolution
            # order: explicit browser_lang arg (from the GO_TO_PAGE task) >
            # PETP_BROWSER_LANG env var > zh-CN default.
            browser_lang = browser_lang or os.environ.get('PETP_BROWSER_LANG', 'zh-CN')
            options.add_argument(f'--lang={browser_lang}')
        else:
            options.add_argument("--start-maximized")
            browser_lang = None

        prefs = {"profile.default_content_settings.popups": 0,
                 "download.default_directory": down_path,
                 "directory_upgrade": True}
        if browser_lang:
            prefs["intl.accept_languages"] = browser_lang

        options.add_experimental_option("prefs", prefs)

        service = Service(executable_path=wdpath)

        chrome = webdriver.Chrome(options=options, service=service)

        chrome.set_page_load_timeout(page_load_timeout)

        if maximize_window and not SeleniumUtil.is_running_in_docker():
            chrome.maximize_window()

        return chrome

    """ UI 5 specific"""

    @staticmethod
    def ui5_change_checkbox(chrome, checkboxid, trueOrFalse):
        SeleniumUtil.call_js(chrome, 'sap.ui.getCore().byId("' + checkboxid + '").setSelected(' + trueOrFalse + '); ')

    @staticmethod
    def ui5_select_checkbox(chrome, checkboxid):
        SeleniumUtil.call_js(chrome, 'sap.ui.getCore().byId("' + checkboxid + '").fireSelect();')

    @staticmethod
    def ui5_click_button(chrome, buttonId):
        SeleniumUtil.call_js(chrome, 'sap.ui.getCore().byId("' + buttonId + '").firePress();')

    @staticmethod
    def remove_footer(chrome):
        SeleniumUtil.call_js(chrome,
                             "var fts = document.getElementsByTagName('footer'); if(!!fts && fts.length > 0) fts[0].remove();")

    """ Common """

    @staticmethod
    def call_js(chrome, js):
        logging.info('call_js :' + js)
        chrome.execute_script(js)

    @staticmethod
    def get_id(ele):
        return ele.get_attribute('id')

    @staticmethod
    def wait_for_seconds(chrome, seconds):
        logging.debug('wait_for_seconds start:' + str(seconds))
        chrome.implicitly_wait(seconds)
        logging.debug('wait_for_seconds end:' + str(seconds))

    @staticmethod
    def move_to_ele_then_click(chrome, ele):
        """Hover-then-click. Same viewport-safety wrapping as ``move_to_ele``.

        First scrolls the element into view; if the ``move+click`` ActionChains
        chain still fails (headless viewport shift, overlay intercept, sticky
        header covering center, etc.), the final fallback is a **JavaScript
        click** — ``element.click()`` invoked in the page context dispatches the
        click event directly without Selenium's coordinate hit-test, so it
        never throws ``ElementClickInterceptedException``. This is the standard
        workaround for headless Chrome where ``ele.click()`` and ActionChains
        both fail on off-viewport / covered elements.
        """
        try:
            chrome.execute_script(
                "arguments[0].scrollIntoView({block: 'center', inline: 'center'});",
                ele,
            )
        except Exception as scroll_err:
            logging.debug('scrollIntoView failed (non-fatal): %s', scroll_err)
        try:
            ActionChains(chrome).move_to_element(ele).click(ele).perform()
            return
        except Exception as move_err:
            logging.debug('move-then-click failed, falling back to JS click: %s', move_err)
        # Last resort: JS click — bypasses coordinate hit-test entirely.
        # Works in headless where every native click path hits intercepted.
        chrome.execute_script("arguments[0].click();", ele)

    @staticmethod
    def click_with_fallback(chrome, ele):
        """Click ``ele`` trying strategies in order, returning which one worked.

        Some Angular Material controls (e.g. Ariba's div[role=button] dropdown
        toggles) respond ONLY to a NATIVE ``ele.click()`` and ignore a
        JS-dispatched click; others need the scroll/ActionChains/JS fallback of
        ``move_to_ele_then_click`` for headless / covered elements. This tries
        native first, then the fallback helper, and returns a short tag
        ('native' | 'move' | 'failed:<ErrType>') so callers can log the tier.
        """
        try:
            ele.click()
            return 'native'
        except Exception:
            try:
                SeleniumUtil.move_to_ele_then_click(chrome, ele)
                return 'move'
            except Exception as ex:
                return 'failed:%s' % type(ex).__name__

    @staticmethod
    def xpath_literal(s):
        """Embed an arbitrary string as an XPath string literal (quote-safe).

        Handles values containing single quotes, double quotes, or both (CJK is
        fine as-is). Shared by processors that build text/attr-match xpaths.
        """
        if "'" not in s:
            return "'" + s + "'"
        if '"' not in s:
            return '"' + s + '"'
        parts = s.split("'")
        return "concat(" + ", \"'\", ".join("'" + p + "'" for p in parts) + ")"

    @staticmethod
    def fill_input_by_label(chrome, aria_label, value, timeout=10):
        """Locate a text input by its aria-label, clear it, and type ``value``.
        Returns True on success, False if the input isn't found. Shared by the
        form-feeder processors (BANK_INFO_FEEDER / CONTACT_FEEDER)."""
        xp = "//input[@aria-label=%s]" % SeleniumUtil.xpath_literal(aria_label)
        eles = SeleniumUtil.get_elements(chrome, 'xpath', xp, timeout)
        if not eles:
            return False
        ele = eles[0]
        try:
            ele.clear()   # some Angular inputs raise on clear(); ignore
        except Exception:
            pass
        ele.send_keys(value)
        logging.info('fill_input_by_label: %r <- %r', aria_label, value)
        return True

    @staticmethod
    def select_type_ahead(chrome, aria_label, option_class, value, timeout=10):
        """Type ``value`` into a type-ahead input (located by aria-label), wait
        for the option panel, then click the option whose visible text EXACTLY
        equals ``value`` — or, if none, the UNIQUE option that CONTAINS it (so a
        province typed as "辽宁" matches the listed "辽宁(070)", while "中国" is
        picked exactly rather than "中立区"/"中非共和国"). Returns True on click."""
        input_xp = "//input[@aria-label=%s]" % SeleniumUtil.xpath_literal(aria_label)
        eles = SeleniumUtil.get_elements(chrome, 'xpath', input_xp, timeout)
        if not eles:
            logging.info('select_type_ahead: input not found: %r', aria_label)
            return False
        ele = eles[0]
        try:
            ele.clear()
        except Exception:
            pass
        ele.send_keys(value)
        time.sleep(0.5)   # let the autocomplete panel render/filter
        js = r"""
        var optClass = arguments[0], want = (arguments[1]||'').trim().toLowerCase();
        var opts = document.querySelectorAll('.' + optClass);
        var contains = [];
        for (var i = 0; i < opts.length; i++) {
            var txt = (opts[i].textContent || '').trim().toLowerCase();
            if (txt === want) { opts[i].scrollIntoView({block:'center'}); opts[i].click(); return 'clicked'; }
            if (txt.indexOf(want) !== -1) contains.push(opts[i]);
        }
        if (contains.length === 1) { contains[0].scrollIntoView({block:'center'}); contains[0].click(); return 'clicked'; }
        return contains.length > 1 ? 'ambiguous' : 'not-found';
        """
        try:
            result = chrome.execute_script(js, option_class, value)
        except Exception as ex:
            logging.debug('select_type_ahead: click-option JS error: %s', ex)
            result = 'error'
        logging.info('select_type_ahead: %r <- %r -> %s', aria_label, value, result)
        return result == 'clicked'

    @staticmethod
    def move_to_ele(chrome, ele):
        """Hover the mouse onto an element.

        Robustness: some elements sit outside the viewport (long forms, lazy
        content). ChromeDriver's ``move_to_element`` throws
        ``MoveTargetOutOfBoundsException`` in that case. We first scroll the
        element into view via JS (block: 'center'), then attempt the hover.
        If the hover still fails we swallow the error — hover is a side
        effect (trigger lazy render / dropdowns), not a hard requirement for
        subsequent operations (click/keyin succeed on non-visible-but-present
        elements as long as they're reachable).
        """
        try:
            chrome.execute_script(
                "arguments[0].scrollIntoView({block: 'center', inline: 'center'});",
                ele,
            )
        except Exception as scroll_err:
            logging.debug('scrollIntoView failed (non-fatal): %s', scroll_err)
        try:
            ActionChains(chrome).move_to_element(ele).perform()
        except Exception as move_err:
            # MoveTargetOutOfBoundsException / StaleElement / etc. — do not
            # let a best-effort hover break the caller.
            logging.debug('move_to_element failed (non-fatal): %s', move_err)

    @staticmethod
    def find_elements_by_css(chrome, cssSelector=".sapMTableTBody .sapMListTblNavCol .sapMLIBImgNav"):
        logging.debug('findElements- by cssSelector:' + cssSelector)
        return chrome.find_elements(By.CSS_SELECTOR, cssSelector)

    @staticmethod
    def find_element_by_css(chrome, cssSelector):
        logging.debug('findElement- by cssSelector:' + cssSelector)
        return chrome.find_element(By.CSS_SELECTOR, cssSelector)

    @staticmethod
    def select_value_by_id(chrome, id, val):
        Select(chrome.find_element(By.ID, id)).select_by_value(val)
        return chrome

    @staticmethod
    def find_element_by_link(chrome, lt):
        logging.debug('find_element_by_link:' + lt)
        return chrome.find_element(By.LINK_TEXT, lt)

    @staticmethod
    def find_element_by_id(chrome, id):
        logging.debug('find_element_by_id:' + id)
        return chrome.find_element(By.ID, id)

    @staticmethod
    def find_elements_by_x_path(chrome, xpath):
        logging.debug('find_elements_by_x_path:' + xpath)
        return chrome.find_elements(By.XPATH, xpath)

    @staticmethod
    def find_element_by_x_path(chrome, xpath):
        logging.debug('find_element_by_x_path:' + xpath)
        return chrome.find_element(By.XPATH, xpath)

    @staticmethod
    def find_sub_element_by_x_path(ele, xpath):
        logging.debug('find_sub_element_by_x_path:' + xpath + ', parent:' + SeleniumUtil.get_id(ele))
        return ele.find_element(By.XPATH, xpath)

    @staticmethod
    def get_data(url, chrome, colcount=11, cssSelector=".sapMTableTBody .sapMListTblCell .sapMText",
                 xpath="//tr/td/span",
                 timeoutInSeconds=200):

        if (chrome is None):
            logging.info("start getting page from url: " + url)
            chrome = SeleniumUtil.get_page(url, xpath, timeoutInSeconds)

        rows = []
        if (chrome is not None):
            logging.debug("find_elements_by_css_selector: " + cssSelector)
            foundElements = chrome.find_elements(By.CSS_SELECTOR, cssSelector)
            logging.debug('find_elements_by_css_selector, found total: ' + str(foundElements.__len__()))

            logging.debug('getting values from UI')
            rows = SeleniumUtil.get_data_from_ele(foundElements, colcount, SeleniumUtil.text_lambda())
            logging.debug('getting values from UI, found total: ' + str(rows.__len__()))

        return rows, chrome

    @staticmethod
    def text_lambda():
        return lambda input: str(input.text)

    @staticmethod
    def get_data_arr_from_ele(foundElements, fun):
        data = []
        for idx, ele in enumerate(foundElements):
            data.append(fun(ele))

        logging.debug("get_data_arr_from_ele element count:" + str(foundElements.__len__())
                      + ", data:" + str(data))

        return data

    @staticmethod
    def get_inner_html_by(chrome, xpath):
        chrome = SeleniumUtil.wait_for_element_xpath_visible(chrome, xpath)
        if chrome is not None:
            ele = SeleniumUtil.find_element_by_x_path(chrome, xpath)
            return ele.text
        else:
            logging.error('unable to find element via xpath:' + xpath)
            return None

    @staticmethod
    def get_data_from_ele(foundElements, colcount, fun):
        rows = []
        col = []
        for idx, span in enumerate(foundElements):
            col.append(fun(span))
            if ((idx + 1) % colcount == 0):
                rows.append(list(col))
                col.clear()

        logging.debug("get_data_from_ele element count:" + str(foundElements.__len__())
                      + ", colcount:" + str(colcount)
                      + ", found row: " + str(rows.__len__())
                      + ", rows:" + str(rows))

        return rows

    @staticmethod
    def get_property_or_attribute(ele, key):
        try:
            value = ele.get_property(key)
        except Exception:
            return ele.get_attribute(key)
        return value if value is not None else ele.get_attribute(key)

    @staticmethod
    def move_to_crm_target_frame(crmurl):

        chrome = SeleniumUtil.get_page_from_url(crmurl)

        chrome = SeleniumUtil.wait_for_element_id_visible(chrome, 'CRMApplicationFrame')
        chrome.switch_to.frame('CRMApplicationFrame')

        if (chrome is None):
            return

        SeleniumUtil.wait_for_element_id_visible(chrome, 'WorkAreaFrame1')
        chrome.switch_to.frame('WorkAreaFrame1')

        return chrome

    @staticmethod
    def move_to_crm_target_header(crmurl):

        chrome = SeleniumUtil.get_page_from_url(crmurl)

        chrome = SeleniumUtil.wait_for_element_id_visible(chrome, 'CRMApplicationFrame')
        chrome.switch_to.frame('CRMApplicationFrame')

        if (chrome is None):
            return

        SeleniumUtil.wait_for_element_id_visible(chrome, 'HeaderFrame')
        chrome.switch_to.frame('HeaderFrame')

        return chrome

    @staticmethod
    def move_back2_parent_frame(chrome):
        chrome.switch_to.parent_frame()
        return chrome

    @staticmethod
    def move2_frame(chrome, frame):
        chrome = SeleniumUtil.wait_for_element_id_visible(chrome, frame)
        chrome.switch_to.frame(frame)
        return chrome

    @staticmethod
    def get_page_from_url(crmurl, download_folder=None, page_load_timeout=180, browser_lang=None):
        chrome = SeleniumUtil.get_webdriver4_chrome(download_folder=download_folder,
                                                    page_load_timeout=page_load_timeout,
                                                    browser_lang=browser_lang)
        chrome.get(crmurl)

        return chrome

    @staticmethod
    def move_to_target_frame(chrome, frames, timeout: int = 60):
        """Switch through a chain of iframes.

        Each frame ID must be PRESENT in the DOM within ``timeout`` seconds
        (not visible — iframes often aren't "visible" by Selenium's rule yet are
        still switchable); otherwise the whole switch is considered a failure and
        ``None`` is returned. On failure the underlying chrome driver is left
        ALIVE (unlike the previous implementation which called ``chrome.quit()``)
        so the caller can decide whether to abort, retry, or continue.

        Two sentinel IDs move OUT of frames instead of into one:
          ``$default$`` -> switch back to the top-level document (default content)
          ``$parent$``  -> switch to the parent frame (one level up)
        They can be mixed with real frame ids, e.g. ["$default$", "SMFrame"].
        """
        original = chrome
        try:
            current = chrome
            for idx, frm in enumerate(frames):
                if frm == '$default$':
                    current.switch_to.default_content()
                    logging.debug("move_to_target_frame: $default$ (top document)@%d", idx)
                    continue
                if frm == '$parent$':
                    current.switch_to.parent_frame()
                    logging.debug("move_to_target_frame: $parent$@%d", idx)
                    continue
                # Wait for PRESENCE, not visibility: an <iframe> element is
                # frequently NOT "visible" by Selenium's rule (zero-size box,
                # layout quirks) — especially in headless — yet switch_to.frame
                # only needs it to exist in the DOM. A visibility wait here times
                # out in headless even though the frame is switchable.
                current = SeleniumUtil.wait_for_element_id_presence(current, frm, timeout=timeout)
                if current is None:
                    logging.error(
                        "move_to_target_frame: iframe '%s' not present within %ds (chain %s, idx=%d)",
                        frm, timeout, frames, idx,
                    )
                    return None
                current.switch_to.frame(frm)
                logging.debug("move_to_target_frame: %s@%d", frm, idx)
                SeleniumUtil.wait_for_seconds(current, 1)
            return current
        except Exception as e:
            logging.error("move_to_target_frame - fail to move_to_target_frame:%s (%s)", frames, e)
            return None

    @staticmethod
    def get_email_page(url):
        chrome = SeleniumUtil.get_webdriver4_chrome()
        logging.debug("page start get_email_page ...")
        chrome.get(url)
        return SeleniumUtil.wait_then_return(chrome, "//table/tbody/tr/td/button", 200)

    @staticmethod
    def get_page(url, xpath, timeout_in_seconds, page_load_timeout=180):
        from selenium.common.exceptions import TimeoutException
        chrome = SeleniumUtil.get_webdriver4_chrome(maximize_window=True, page_load_timeout=page_load_timeout)
        logging.debug(f"page start rendering... (page_load_timeout={page_load_timeout}s)")
        try:
            chrome.get(url)
        except TimeoutException:
            logging.warning(f"page_load_timeout({page_load_timeout}s) exceeded for url: {url}, "
                            f"still trying to locate element: {xpath}")
        return SeleniumUtil.wait_then_return(chrome, xpath, timeout_in_seconds)

    @staticmethod
    def full_screen(chrome):
        chrome.maximize_window()
        logging.debug('full_screen - maximize_window')

    @staticmethod
    def screenshot(chrome, picname):
        SeleniumUtil.full_screenshot(chrome, os.path.realpath('screenshot') + '/' + picname)

    @staticmethod
    def screenshot_with_crop_by_xpath(chrome, xpath, picname):
        SeleniumUtil.screenshot_by_x_path(chrome, xpath, os.path.realpath('screenshot') + '/' + picname,
                                          os.path.realpath('screenshot') + '/fullscreen_tmp.png')

    @staticmethod
    def full_screenshot(chrome, filepath):
        chrome.save_screenshot(filepath)
        logging.debug('Capture full screenshot to: ' + filepath)

    @staticmethod
    def screenshot_by_x_path(chrome, xpath, filepath, tmppic_path, padding=0):
        SeleniumUtil.wait_for_element_xpath_visible(chrome, xpath)

        rect = chrome.execute_script("""
            var el = document.evaluate(arguments[0], document, null,
                XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue;
            return el ? el.getBoundingClientRect() : null;
        """, xpath)

        if rect is None:
            raise Exception(f'screenshot_by_x_path: element not found for xpath: {xpath}')

        dpr = chrome.execute_script("return window.devicePixelRatio") or 1
        x      = int((rect['x']                    - padding) * dpr)
        y      = int((rect['y']                    - padding) * dpr)
        right  = int((rect['x'] + rect['width']    + padding) * dpr)
        bottom = int((rect['y'] + rect['height']   + padding) * dpr)

        chrome.save_screenshot(tmppic_path)
        SeleniumUtil.image_crop(tmppic_path, filepath, x, y, right, bottom)

    @staticmethod
    def screenshot_with_crop(chrome, left, top, right, bottom, filepath, tmppic_path, show=False, format=None):
        chrome.save_screenshot(tmppic_path)
        SeleniumUtil.image_crop(tmppic_path, filepath, left, top, right, bottom, show, format)

    @staticmethod
    def image_crop(filepath, targetpath, x, y, x2, y2, show=False, format=None):
        if os.path.isfile(filepath):

            im = Image.open(filepath)
            im = im.crop((x, y, x2, y2))
            im.save(targetpath, format=format, quality=95, subsampling=0)
            logging.debug('image_crop file:' + filepath + ' [left:' + str(x) + ', top:' + str(y) + ', right:' + str(
                x2) + ', lower:' + str(y2) + ']')
            if show:
                im.show()

    @staticmethod
    def wait_then_return(chrome, xpath, timeoutInSeconds, retry=2):
        from selenium.common.exceptions import TimeoutException
        logging.debug("waiting page rendering.")
        for attempt in range(1, retry + 1):
            try:
                WebDriverWait(chrome, timeoutInSeconds).until(
                    EC.presence_of_element_located((By.XPATH, xpath))
                )
                logging.debug("page rendered as expected.")
                return chrome
            except TimeoutException:
                logging.warning(f"wait_then_return - attempt {attempt}/{retry} timed out "
                                f"after {timeoutInSeconds}s, xpath: {xpath}")
            except Exception as e:
                logging.error(f"wait_then_return - unexpected error: {e}, xpath: {xpath}")
                break
        chrome.quit()
        logging.error(f"wait_then_return - all {retry} attempts failed, xpath: {xpath}")
        return None

    @staticmethod
    def wait_for_element_id_visible(chrome, eleId, timeout=60):
        logging.debug("start waiting wait_for_element_id_visible:" + eleId)
        try:
            WebDriverWait(chrome, timeout).until(EC.visibility_of_element_located((By.ID, eleId)))
            logging.debug("done waiting wait_for_element_id_visible:" + eleId)
            return chrome
        except:
            logging.warning(
                f"wait_for_element_id_visible - fail to wait within {timeout} seconds, associated with eleId:" + eleId)
            return None

    @staticmethod
    def wait_for_element_id_presence(chrome, eleId, timeout=60):
        logging.debug("start waiting wait_for_element_id_presence:" + eleId)
        try:
            WebDriverWait(chrome, timeout).until(EC.presence_of_element_located((By.ID, eleId)))
            logging.debug("done waiting wait_for_element_id_presence:" + eleId)
            return chrome
        except:
            logging.warning(
                f"wait_for_element_id_presence - fail to wait within {timeout} seconds, associated with eleId:" + eleId)
            return None

    @staticmethod
    def wait_for_element_css_visible(chrome, cssSelector, timeout=60):
        logging.debug("start waiting wait_for_element_css_visible:" + cssSelector)
        try:
            WebDriverWait(chrome, timeout).until(EC.visibility_of_element_located((By.CSS_SELECTOR, cssSelector)))
            logging.debug("done waiting wait_for_element_css_visible:" + cssSelector)
            return chrome
        except:
            logging.warning(
                f"wait_for_element_css_visible - fail to wait within {timeout} seconds, associated with css:" + cssSelector)
            return None

    @staticmethod
    def wait_for_element_css_presence(chrome, cssSelector, timeout=60):
        logging.debug("start waiting wait_for_element_css_presence:" + cssSelector)
        try:
            WebDriverWait(chrome, timeout).until(EC.presence_of_element_located((By.CSS_SELECTOR, cssSelector)))
            logging.debug("done waiting wait_for_element_css_presence:" + cssSelector)
            return chrome
        except:
            logging.warning(
                f"wait_for_element_css_presence - fail to wait within {timeout} seconds, associated with css:" + cssSelector)
            return None

    @staticmethod
    def wait_for_element_xpath_visible(chrome, xpath, timeout=60):
        logging.debug("start waiting wait_for_element_xpath_visible:" + xpath)
        try:
            WebDriverWait(chrome, timeout).until(EC.visibility_of_element_located((By.XPATH, xpath)))
            logging.debug("done waiting wait_for_element_xpath_visible:" + xpath)
            return chrome
        except:
            logging.warning(
                f"wait_for_element_xpath_visible - fail to wait within {timeout} seconds, associated with xpath:" + xpath)
            return None

    @staticmethod
    def wait_for_element_xpath_presence(chrome, xpath, timeout=60):
        logging.debug("start waiting wait_for_element_xpath_presence:" + xpath)
        try:
            WebDriverWait(chrome, timeout).until(EC.presence_of_element_located((By.XPATH, xpath)))
            logging.debug("done waiting wait_for_element_xpath_presence:" + xpath)
            return chrome
        except:
            logging.warning(
                f"wait_for_element_xpath_presence - fail to wait within {timeout} seconds, associated with xpath:" + xpath)
            return None

    @staticmethod
    def wait_for_element_xpath_presence_then_move2(chrome, xpath, timeout=60):
        logging.debug("start waiting wait_for_element_xpath_presence_then_move2:" + xpath)
        try:
            WebDriverWait(chrome, timeout).until(EC.presence_of_element_located((By.XPATH, xpath)))
            logging.debug("done waiting wait_for_element_xpath_presence:" + xpath)
            SeleniumUtil.move_to_ele(chrome, SeleniumUtil.find_element_by_x_path(chrome, xpath))
            return chrome
        except:
            logging.warning(
                f"wait_for_element_xpath_presence - fail to wait within {timeout} seconds, associated with xpath:" + xpath)
            return None

    @staticmethod
    def wait_for_element_link_visible(chrome, link, timeout=60):
        logging.debug("start waiting wait_for_element_link_visible:" + link)
        try:
            WebDriverWait(chrome, timeout).until(EC.visibility_of_element_located((By.LINK_TEXT, link)))
            logging.debug("done waiting wait_for_element_link_visible:" + link)
            return chrome
        except:
            logging.warning(
                f"wait_for_element_link_visible - fail to wait within {timeout} seconds, associated with link:" + link)
            return None

    @staticmethod
    def wait_for_element_link_presence(chrome, link, timeout=60):
        logging.debug("start waiting wait_for_element_link_presence:" + link)
        try:
            WebDriverWait(chrome, timeout).until(EC.presence_of_element_located((By.LINK_TEXT, link)))
            logging.debug("done waiting wait_for_element_link_presence:" + link)
            return chrome
        except:
            logging.warning(
                f"wait_for_element_link_presence - fail to wait within {timeout} seconds, associated with link:" + link)
            return None

    @staticmethod
    def wait_ele_visiable_then_click_by_xpath(chrome, xpath, fn=None):
        chrome = SeleniumUtil.wait_for_element_xpath_visible(chrome, xpath)
        ele = SeleniumUtil.find_element_by_x_path(chrome, xpath)
        if fn is None:
            ele.click()
        elif fn(ele):
            logging.debug(f'fn return true, click on: {xpath}')
            ele.click()
        else:
            logging.debug(f'fn return false, skip click on: {xpath}')
        return chrome

    @staticmethod
    def get_elements(chrome, by: str, identity: str, timeout=200):
        if by == 'xpath':
            return SeleniumUtil.get_elements_by(chrome, xpath=identity, timeout=timeout)
        if by == 'css':
            return SeleniumUtil.get_elements_by(chrome, css=identity, timeout=timeout)

    @staticmethod
    def get_elements_by(chrome, xpath=None, css=None, timeout=200):

        if not xpath == None:
            c = SeleniumUtil.wait_for_element_xpath_visible(chrome, xpath, timeout)
            if c is None:
                return []
            return SeleniumUtil.find_elements_by_x_path(chrome, xpath)

        if not css == None:
            c = SeleniumUtil.wait_for_element_css_visible(chrome, css, timeout)
            if c is None:
                return []
            return SeleniumUtil.find_elements_by_css(chrome, css)

    @staticmethod
    def get_element_by(chrome, by: str, identity: str, timeout=200):
        if by == 'id':
            return SeleniumUtil.get_element_by_id_with_wait(chrome, identity, timeout=timeout)
        elif by == 'xpath':
            return SeleniumUtil.get_element_by_xpath_with_wait(chrome, identity, timeout=timeout)
        elif by == 'link':
            return SeleniumUtil.get_element_by_link_with_wait(chrome, identity, timeout=timeout)
        elif by == 'css':
            return SeleniumUtil.get_element_by_css_with_wait(chrome, identity, timeout=timeout)
        else:
            raise Exception('unsupported by: ' + by)

    def get_element_by_id_with_wait(chrome, id, timeout=200):
        c = SeleniumUtil.wait_for_element_id_presence(chrome, id, timeout)
        if c is None:
            return None
        ele = SeleniumUtil.find_element_by_id(chrome, id)
        SeleniumUtil.move_to_ele(chrome, ele)
        c = SeleniumUtil.wait_for_element_id_visible(chrome, id, timeout)
        if c is None:
            return None
        return SeleniumUtil.find_element_by_id(chrome, id)

    def get_element_by_xpath_with_wait(chrome, xpath, timeout=200):
        c = SeleniumUtil.wait_for_element_xpath_presence(chrome, xpath, timeout)
        if c is None:
            return None
        ele = SeleniumUtil.find_element_by_x_path(chrome, xpath)
        SeleniumUtil.move_to_ele(chrome, ele)
        c = SeleniumUtil.wait_for_element_xpath_visible(chrome, xpath, timeout)
        if c is None:
            return None
        return SeleniumUtil.find_element_by_x_path(chrome, xpath)

    def get_element_by_link_with_wait(chrome, link, timeout=200):
        c = SeleniumUtil.wait_for_element_link_presence(chrome, link, timeout)
        if c is None:
            return None
        ele = SeleniumUtil.find_element_by_link(chrome, link)
        SeleniumUtil.move_to_ele(chrome, ele)
        c = SeleniumUtil.wait_for_element_link_visible(chrome, link, timeout)
        if c is None:
            return None
        return SeleniumUtil.find_element_by_link(chrome, link)

    def get_element_by_css_with_wait(chrome, css, timeout=200):
        c = SeleniumUtil.wait_for_element_css_presence(chrome, css, timeout)
        if c is None:
            return None
        ele = SeleniumUtil.find_element_by_css(chrome, css)
        SeleniumUtil.move_to_ele(chrome, ele)
        c = SeleniumUtil.wait_for_element_css_visible(chrome, css, timeout)
        if c is None:
            return None
        return SeleniumUtil.find_element_by_css(chrome, css)
