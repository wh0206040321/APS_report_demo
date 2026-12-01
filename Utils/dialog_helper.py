# -*- coding: utf-8 -*-
"""错误弹窗清理工具。

网络波动时被测系统会弹出 UnknownError / Network Error 一类的 iView 模态框，
它的遮罩层 .ivu-modal-mask 会拦截页面上的所有点击。在 module 级共享浏览器的
场景下，一旦某个用例留下这种弹窗，后续用例就会连锁失败。

真实弹窗 DOM（本项目实测）：
    <div class="ivu-modal-content">
      <div class="ivu-modal-body">
        <div class="ivu-modal-confirm">
          <div class="ivu-modal-confirm-head">
            <div class="ivu-modal-confirm-head-icon ivu-modal-confirm-head-icon-error">...</div>
            <div class="ivu-modal-confirm-head-title">UnknownError</div>
          </div>
          <div class="ivu-modal-confirm-body"><div>Network Error</div></div>
          <div class="ivu-modal-confirm-footer">
            <button type="button" class="ivu-btn ivu-btn-primary"><span>确定</span></button>
          </div>
        </div>
      </div>
    </div>

注意：该弹窗根节点可能直接就是 .ivu-modal-content，未必存在 .ivu-modal-wrap 外层。
因此这里以 .ivu-modal-content 作为唯一匹配容器，wrap 有无都能命中。
"""
import logging
import os
import time

from selenium.common.exceptions import (
    WebDriverException,
    StaleElementReferenceException,
)
from selenium.webdriver.common.by import By

from Utils.screenshot_helper import is_driver_alive

logger = logging.getLogger(__name__)

# 是否在清理错误弹窗后刷新当前页面（默认开启）。
# 设成 0 可关闭：DIALOG_REFRESH_AFTER_DISMISS=0
REFRESH_AFTER_DISMISS = os.getenv("DIALOG_REFRESH_AFTER_DISMISS", "1") != "0"

# 刷新后若落到 Chrome 断网/错误页，最多重试几次、每次间隔多少秒。
# 可用 DIALOG_REFRESH_MAX_RETRY / DIALOG_REFRESH_RETRY_INTERVAL 调整。
REFRESH_MAX_RETRY = int(os.getenv("DIALOG_REFRESH_MAX_RETRY", "3"))
REFRESH_RETRY_INTERVAL = float(os.getenv("DIALOG_REFRESH_RETRY_INTERVAL", "10"))

# 刷新后若页面一直停在 loading 动画（.loadingbox），持续多少秒算卡住并重新刷新。
# 可用 DIALOG_LOADING_TIMEOUT / DIALOG_LOADING_MAX_RETRY / DIALOG_LOADING_POLL_INTERVAL 调整。
LOADING_TIMEOUT = float(os.getenv("DIALOG_LOADING_TIMEOUT", "15"))
LOADING_MAX_RETRY = int(os.getenv("DIALOG_LOADING_MAX_RETRY", "2"))
LOADING_POLL_INTERVAL = float(os.getenv("DIALOG_LOADING_POLL_INTERVAL", "10"))

# 最近一次确认正常的页面 URL，作为错误页恢复时的兜底目标
_LAST_GOOD_URL = None

# 命中任一关键字即判定为"需要清理的错误弹窗"
ERROR_DIALOG_KEYWORDS = (
    "UnknownError",
    "Network Error",
    "network error",
    "NETWORK ERROR",
    "服务器内部错误",
    "请求超时",
    "连接超时",
    "Service Unavailable",
    'Bad Gateway',
)

# 主匹配容器：真实弹窗里根节点就是它，比 .ivu-modal-wrap 更可靠
MODAL_CONTENT_CSS = "div.ivu-modal-content"
MASK_CSS = "div.ivu-modal-mask"

# 项目自带的全屏 loading 遮罩，刷新后一直不消失说明请求卡住了
LOADING_CSS = "div.loadingbox"

# Chrome 自带错误页（断网 / 连接失败 / 超时等）的识别特征。
# 刷新时如果恰好断网，会落到这种页面而不是被测系统，必须识别出来并恢复。
_CHROME_ERROR_URL_MARKERS = ("chrome-error://", "chromewebdata")
_CHROME_ERROR_CODES = (
    "ERR_INTERNET_DISCONNECTED",
    "ERR_CONNECTION_REFUSED",
    "ERR_NAME_NOT_RESOLVED",
    "ERR_TIMED_OUT",
    "ERR_CONNECTION_TIMED_OUT",
    "ERR_PROXY_CONNECTION_FAILED",
    "ERR_ADDRESS_UNREACHABLE",
    "ERR_NETWORK_CHANGED",
    "ERR_EMPTY_RESPONSE",
    "ERR_CONNECTION_RESET",
    "ERR_SSL_PROTOCOL_ERROR",
    "DNS_PROBE_FINISHED_NXDOMAIN",
)
_CHROME_ERROR_MESSAGES = (
    "未连接到互联网",
    "无法访问此网站",
    "无法显示此网页",
    "此网站无法提供安全连接",
    "找不到该网站",
    "This site can't be reached",
    "No internet",
)
_JS_PAGE_TEXT = (
    "return [document.title || '', "
    "document.body ? (document.body.innerText || '') : ''].join('\\n');"
)

# 关闭按钮候选（按优先级）：确定按钮文本优先，其次按 footer 容器定位，最后右上角关闭
_CLOSE_BUTTON_XPATHS = (
    ".//button[.//span[contains(text(),'确定') or contains(text(),'知道了') "
    "or contains(text(),'关闭') or contains(text(),'OK')]]",
    ".//div[contains(@class,'ivu-modal-confirm-footer')]//button",
    ".//div[contains(@class,'ivu-modal-footer')]//button",
    ".//a[contains(@class,'ivu-modal-close')]",
)

# 移除节点时连带外层 wrap 一起删，避免残留全屏层继续拦截点击
_REMOVE_MODAL_JS = (
    "var n=arguments[0];"
    "var w=n && n.closest ? n.closest('.ivu-modal-wrap') : null;"
    "if(w && w.parentNode){w.parentNode.removeChild(w);}"
    "else if(n && n.parentNode){n.parentNode.removeChild(n);}"
)

_REMOVE_NODE_JS = (
    "var n=arguments[0];"
    "if(n && n.parentNode){n.parentNode.removeChild(n);}"
)


def _find_close_button(container):
    """在弹窗内查找可点击的关闭按钮，找不到返回 None。"""
    for xpath in _CLOSE_BUTTON_XPATHS:
        try:
            found = container.find_elements(By.XPATH, xpath)
        except WebDriverException:
            continue
        if found:
            return found[0]
    return None


def _remember_good_url(driver):
    """记录最近一次确认正常的页面 URL，供错误页恢复时兜底使用。"""
    global _LAST_GOOD_URL
    try:
        url = driver.current_url or ""
    except WebDriverException:
        return
    low = url.lower()
    if low.startswith(("http://", "https://")) and not any(
        m in low for m in _CHROME_ERROR_URL_MARKERS
    ):
        _LAST_GOOD_URL = url


def _is_chrome_error_page(driver) -> bool:
    """当前页是否是 Chrome 自带错误页（断网、连接失败、超时等）。"""
    if not is_driver_alive(driver):
        return False
    try:
        url = driver.current_url or ""
    except WebDriverException:
        return False
    if any(marker in url.lower() for marker in _CHROME_ERROR_URL_MARKERS):
        return True
    try:
        text = driver.execute_script(_JS_PAGE_TEXT) or ""
    except WebDriverException:
        return False
    upper = text.upper()
    return (
        any(code in upper for code in _CHROME_ERROR_CODES)
        or any(msg in text for msg in _CHROME_ERROR_MESSAGES)
    )


def _restore_error_page(driver, target_url=None) -> bool:
    """从 Chrome 错误页恢复：按间隔重试，优先回到刷新前的 URL。"""
    global _LAST_GOOD_URL

    candidate = target_url
    low = (candidate or "").lower()
    if not low.startswith(("http://", "https://")) or any(
        m in low for m in _CHROME_ERROR_URL_MARKERS
    ):
        candidate = _LAST_GOOD_URL

    for attempt in range(1, REFRESH_MAX_RETRY + 1):
        time.sleep(REFRESH_RETRY_INTERVAL)
        try:
            if candidate:
                driver.get(candidate)  # 与刷新同 URL，保留 hash 路由
            else:
                driver.refresh()
        except WebDriverException as e:
            logger.warning(
                "[弹窗清理] 错误页恢复第 %d 次失败: %s", attempt, e
            )
            continue

        if not is_driver_alive(driver) or not _is_chrome_error_page(driver):
            _remember_good_url(driver)
            logger.info("[弹窗清理] 错误页已恢复（第 %d 次重试）", attempt)
            return True

    logger.error(
        "[弹窗清理] 连续 %d 次重试后仍是 Chrome 错误页，网络可能仍未恢复；"
        "后续用例可能受影响",
        REFRESH_MAX_RETRY,
    )
    return False


def _is_loading_visible(driver) -> bool:
    """当前页面是否显示项目自带的 loading 遮罩（.loadingbox）。"""
    if not is_driver_alive(driver):
        return False
    try:
        nodes = driver.find_elements(By.CSS_SELECTOR, LOADING_CSS)
    except WebDriverException:
        return False
    for node in nodes:
        try:
            if node.is_displayed():
                return True
        except (WebDriverException, StaleElementReferenceException):
            continue
    return False


def _wait_stuck_loading(driver) -> bool:
    """刷新后若 loading 动画持续超过阈值，自动重新刷新页面。

    - 页面没有 loadingbox 时立即返回 True，零等待；
    - loading 出现后开始计时，消失即返回 True；
    - 持续可见超过 LOADING_TIMEOUT 秒则 refresh 一次，最多重刷 LOADING_MAX_RETRY 次；
    - 等待期间若出现 Chrome 断网错误页，转交断网恢复流程。
    """
    for attempt in range(1, LOADING_MAX_RETRY + 2):
        started = time.time()
        while True:
            if not is_driver_alive(driver):
                return False

            # 等待期间又断网了，交给已有的断网页恢复逻辑
            if _is_chrome_error_page(driver):
                logger.warning("[弹窗清理] loading 等待期间出现 Chrome 错误页，转入断网恢复")
                return _restore_error_page(driver)

            if not _is_loading_visible(driver):
                if attempt > 1:
                    logger.info(
                        "[弹窗清理] loading 已消失（第 %d 次重刷后）", attempt - 1
                    )
                return True

            if time.time() - started >= LOADING_TIMEOUT:
                break
            time.sleep(LOADING_POLL_INTERVAL)

        if attempt > LOADING_MAX_RETRY:
            logger.error(
                "[弹窗清理] loading 持续超过 %s 秒，已重刷 %d 次仍未恢复，"
                "后续用例可能受影响",
                LOADING_TIMEOUT,
                LOADING_MAX_RETRY,
            )
            return False

        logger.warning(
            "[弹窗清理] loading 持续 %s 秒未消失，第 %d 次重新刷新页面",
            LOADING_TIMEOUT,
            attempt,
        )
        try:
            driver.refresh()
        except WebDriverException as e:
            logger.warning("[弹窗清理] loading 超时重刷失败: %s", e)

    return False


def _safe_refresh(driver) -> bool:
    """安全刷新：刷新后检测断网错误页与卡住的 loading 动画，异常时自动恢复。"""
    target_url = None
    try:
        target_url = driver.current_url
    except WebDriverException:
        pass

    try:
        driver.refresh()
    except WebDriverException as e:
        # 断网时 refresh 可能直接抛超时/连接异常，此时页面也可能已是错误页
        logger.warning("[弹窗清理] 刷新页面异常: %s", e)

    if not is_driver_alive(driver):
        return False
    if not _is_chrome_error_page(driver):
        _remember_good_url(driver)
        return _wait_stuck_loading(driver)

    logger.warning(
        "[弹窗清理] 刷新后落到 Chrome 错误页（ERR_INTERNET_DISCONNECTED 等），"
        "开始自动恢复"
    )
    if not _restore_error_page(driver, target_url):
        return False

    # 断网页恢复后页面可能正在重新加载，同样检查 loading 是否卡住
    return _wait_stuck_loading(driver)


def has_error_dialog(driver) -> bool:
    """当前页面是否存在错误弹窗（只读判断，不做任何改动）。"""
    if not is_driver_alive(driver):
        return False
    try:
        modals = driver.find_elements(By.CSS_SELECTOR, MODAL_CONTENT_CSS)
    except WebDriverException:
        return False
    for modal in modals:
        try:
            if modal.is_displayed() and any(
                k in (modal.text or "") for k in ERROR_DIALOG_KEYWORDS
            ):
                return True
        except (WebDriverException, StaleElementReferenceException):
            continue
    return False


def dismiss_error_dialogs(driver, max_wait=2.0) -> int:
    """关闭错误弹窗并清除遮罩层，返回本轮清理的弹窗数量。

    策略：
    1. 只动"错误弹窗"，正常业务弹窗（删除确认等）不处理；
    2. 优先点击"确定/关闭"按钮，让页面走正常销毁流程；
    3. 按钮不存在或点击无效时，JS 移除弹窗节点（连带外层 wrap）；
    4. 最后无条件清除残留的 .ivu-modal-mask，确保点击不再被拦截；
    5. 若本轮真的清掉了错误弹窗，刷新当前页面一次，清掉失败请求留下的脏状态。
       只有检测到弹窗才刷新，正常用例不会触发，避免打断用例间的数据依赖；
    6. 刷新后若落到 Chrome 断网错误页（ERR_INTERNET_DISCONNECTED 等），
       自动等待重试并回到原 URL；下次进入时若发现浏览器仍停在错误页也会先恢复，
       避免后续用例在错误页上连锁失败；
    7. 刷新后若页面一直停在 loading 动画（.loadingbox）超过 15 秒，
       自动重新刷新（最多 2 次），避免后续用例卡在加载态。

    Args:
        driver: WebDriver 或 SelfHealingDriver 实例。
        max_wait: 最多轮询等待的秒数，应对弹窗异步出现的情况。

    Returns:
        int: 清理掉的弹窗个数（0 表示没有需要清理的弹窗）。
    """
    if not is_driver_alive(driver):
        return 0

    # 入口保护：浏览器如果已经停在 Chrome 断网/错误页（上次刷新遗留），
    # 这里先尝试恢复，否则后续用例全会在错误页上执行
    if _is_chrome_error_page(driver):
        _restore_error_page(driver)
    else:
        _remember_good_url(driver)

    closed = 0
    deadline = time.time() + max_wait

    while time.time() < deadline:
        handled = False

        try:
            modals = driver.find_elements(By.CSS_SELECTOR, MODAL_CONTENT_CSS)
        except WebDriverException:
            break

        for modal in modals:
            try:
                if not modal.is_displayed():
                    continue
                text = modal.text or ""
                if not any(k in text for k in ERROR_DIALOG_KEYWORDS):
                    continue  # 正常业务弹窗，保持不动

                button = _find_close_button(modal)
                if button is not None:
                    # 优先点"确定"，走正常销毁流程
                    try:
                        button.click()
                    except WebDriverException:
                        try:
                            driver.execute_script("arguments[0].click();", button)
                        except WebDriverException:
                            pass

                    # 关键：点击后确认弹窗真的消失了。
                    # Vue 未及时销毁 / 事件未绑定时弹窗仍会赖着，此时强制移除。
                    time.sleep(0.3)
                    still_visible = False
                    try:
                        still_visible = modal.is_displayed()
                    except StaleElementReferenceException:
                        still_visible = False  # 元素已销毁，正是期望结果
                    except WebDriverException:
                        still_visible = False

                    if still_visible:
                        logger.debug(
                            "[弹窗清理] 点击确定后弹窗仍在，改用 JS 强制移除"
                        )
                        driver.execute_script(_REMOVE_MODAL_JS, modal)
                else:
                    # 找不到按钮，直接 JS 移除
                    driver.execute_script(_REMOVE_MODAL_JS, modal)

                closed += 1
                handled = True
                logger.warning(
                    "[弹窗清理] 已关闭错误弹窗: %s", " ".join(text.split())[:80]
                )
                time.sleep(0.2)
            except (WebDriverException, StaleElementReferenceException) as e:
                logger.debug("[弹窗清理] 处理单个弹窗时跳过: %s", e)
                continue

        # 兜底：移除残留遮罩层，即使弹窗节点已被页面自身清理
        try:
            masks = driver.find_elements(By.CSS_SELECTOR, MASK_CSS)
            for mask in masks:
                try:
                    if mask.is_displayed():
                        driver.execute_script(_REMOVE_NODE_JS, mask)
                        handled = True
                except WebDriverException:
                    pass
        except WebDriverException:
            pass

        if not handled:
            break

    if closed:
        logger.info("[弹窗清理] 本轮共清理 %d 个错误弹窗", closed)

        # 只在实际清掉弹窗后刷新：网络错误往往伴随脏状态（未加载的数据、
        # 半开的抽屉/弹窗），刷新能让后续用例拿到干净页面。
        # 注意用 refresh() 而非 get(url)，不丢失当前 hash 路由。
        if REFRESH_AFTER_DISMISS:
            if _safe_refresh(driver):
                logger.info("[弹窗清理] 已刷新当前页面，恢复干净状态")
            else:
                logger.warning("[弹窗清理] 刷新后未能恢复到正常页面")

    return closed
