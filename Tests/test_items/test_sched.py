import logging
from time import sleep

import allure
import pytest
from selenium.common.exceptions import WebDriverException, StaleElementReferenceException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from Pages.itemsPage.login_page import LoginPage
from Pages.itemsPage.sched_page import SchedPage
from Pages.systemPage.expression_page import ExpressionPage
from Utils.data_driven import DateDriver
from Utils.driver_manager import create_driver, safe_quit, capture_screenshot


@pytest.fixture(scope="module")  # (scope="class")这个参数表示整个测试类共用同一个浏览器，默认一个用例执行一次
def login_to_sched():
    driver = None
    try:
        """初始化并返回 driver"""
        date_driver = DateDriver()
        # 初始化 driver
        driver = create_driver(date_driver.driver_path)
        driver.implicitly_wait(3)

        # 初始化登录页面
        page = LoginPage(driver)  # 初始化登录页面
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        url = date_driver.url
        print(f"[INFO] 正在导航到 URL: {url}")
        # 尝试访问 URL，捕获连接错误
        for attempt in range(2):
            try:
                page.navigate_to(url)
                break
            except WebDriverException as e:
                capture_screenshot(driver, f"login_fail_{attempt + 1}")
                logging.warning(f"第 {attempt + 1} 次连接失败: {e}")
                driver.refresh()
                sleep(date_driver.URL_RETRY_WAIT)
        else:
            logging.error("连接失败多次，测试中止")
            safe_quit(driver)
            raise RuntimeError("无法连接到登录页面")

        page.login(date_driver.username, date_driver.password, date_driver.planning)
        page.click_button('(//span[text()="计划运行"])[1]')  # 点击计划运行
        page.click_button('(//span[text()="方案管理"])[1]')  # 点击方案管理
        page.click_button('(//span[text()="计划方案管理"])[1]')  # 点击计划方案管理
        sched.wait_for_el_loading_mask()
        sleep(3)
        yield driver  # 提供给测试用例使用
    finally:
        if driver:
            safe_quit(driver)


@allure.feature("方案管理表测试用例")
@pytest.mark.run(order=17)
class TestSchedPage:
    @allure.story("添加方案管理信息 不填写数据点击确认 不允许提交")
    # @pytest.mark.run(order=1)
    def test_sched_addfail1(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.click_add_schedbutton()  # 点击添加方案

        sched.click_name_ok()  # 点击确定
        message = sched.get_error_messagetext()
        sched.click_button('(//button[span[text()="取消"]])[2]')
        # 检查元素是否包含子节点
        assert message == "名称不能为空"
        assert not sched.has_fail_message()

    @allure.story("添加方案管理信息 只填写复制方案 不允许提交")
    # @pytest.mark.run(order=1)
    def test_sched_addfail2(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage

        sched.click_add_schedbutton()  # 点击添加方案
        sched.click_button('//div[label[text()="创建方式"]]//label[text()="复制方案"]')
        sched.click_button(
            '//label[text()="选择复制的方案"]/following-sibling::div/div'
        )  # 点击下拉框
        sleep(1)
        sched.click_button('//li[text()="排产方案（工序级）"]')

        sched.click_name_ok()  # 点击确定
        message = sched.get_error_messagetext()
        sched.click_button('(//button[span[text()="取消"]])[2]')
        # 检查元素是否包含子节点
        assert message == "名称不能为空"
        assert not sched.has_fail_message()

    @allure.story("添加方案管理信息 添加重复 不允许提交")
    # @pytest.mark.run(order=1)
    def test_sched_addrepeat(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage

        sched.click_add_schedbutton()  # 点击添加方案
        sched.enter_texts(
            '//label[text()="名称"]/following-sibling::div//input', "排产方案（工序级）"
        )

        sched.click_name_ok()  # 点击确定
        message = sched.get_error_message()
        sched.click_button('(//button[span[text()="取消"]])[2]')
        # 检查元素是否包含子节点
        assert message == "计划方案已存在"
        assert not sched.has_fail_message()

    @allure.story("添加复制方案成功")
    # @pytest.mark.run(order=1)
    def test_sched_addrepeatsuccess(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage

        sched.click_add_schedbutton()  # 点击添加方案
        name = "22"
        sched.enter_texts(
            '//label[text()="名称"]/following-sibling::div//input', f"{name}"
        )
        sched.click_button('//div[label[text()="创建方式"]]//label[text()="复制方案"]')

        sched.click_button(
            '//label[text()="选择复制的方案"]/following-sibling::div/div'
        )  # 点击下拉框
        sleep(1)
        sched.click_button('//li[text()="排产方案（工序级）"]')
        sched.click_name_ok()  # 点击确定
        sched.click_save_button()  # 点击保存
        sleep(1)

        element = driver.find_element(
            By.XPATH, f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span'
        )
        driver.execute_script("arguments[0].scrollIntoView();", element)

        # 判断下拉框为打开还是关闭
        sleep(1)
        sel = sched.get_find_element_xpath(
            f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span'
        )
        if "ivu-tree-arrow-open" not in sel.get_attribute("class"):
            sched.click_button(f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span')

        addtext = sched.get_find_element_xpath(
            f'//div[contains(@class,"ivu-radio-group-button")]/label[text()="{name}"]'
        ).get_attribute('innerText')
        addtext1 = sched.get_find_element_xpath(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/span[2]'
        ).get_attribute('innerText')
        addul = driver.find_elements(
            By.XPATH,
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul',
        )
        assert addtext == name and addtext1 == name and len(addul) > 0
        assert not sched.has_fail_message()

    @allure.story("删除刚才添加的方案")
    # @pytest.mark.run(order=1)
    def test_sched_delsched1(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        # 选中为22的方案
        name = '22'
        sched.click_button(
            f'//div[contains(@class,"ivu-radio-group-button")]/label[text()="{name}"]'
        )
        sched.click_del_schedbutton()  # 点击删除
        sched.click_button('//div[@class="ivu-modal-confirm"]//span[text()="确定"]')

        # 点击保存
        sched.click_save_button()
        ele = driver.find_elements(
            By.XPATH,
            f'//div[contains(@class,"ivu-radio-group-button")]/label[text()="{name}"]',
        )
        assert len(ele) == 0
        assert not sched.has_fail_message()

    @allure.story("添加方案成功")
    # @pytest.mark.run(order=1)
    def test_sched_addsuccess(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = '33'
        sched.click_add_schedbutton()  # 点击添加方案
        sched.enter_texts('//label[text()="名称"]/following-sibling::div//input', name)
        sched.click_name_ok()  # 点击确定
        sched.click_save_button()  # 点击保存
        sleep(1)
        addtext = sched.get_find_element_xpath(
            f'//div[contains(@class,"ivu-radio-group-button")]/label[text()="{name}"]'
        ).get_attribute('innerText')
        addtext1 = sched.get_find_element_xpath(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/span[2]'
        ).get_attribute('innerText')
        addul = driver.find_elements(
            By.XPATH,
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul',
        )
        assert addtext == "33" and addtext1 == "33" and len(addul) == 0
        assert not sched.has_fail_message()

    @allure.story("没有选中行 添加命令 添加失败")
    # @pytest.mark.run(order=1)
    def test_sched_addcommandfail(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage

        # 选中命令点击添加
        sched.click_button(
            '//div[@class="command-select-list"]/div[1]'
        )
        sched.click_add_commandbutton()
        message = sched.get_error_message()
        # 检查元素是否包含子节点
        sleep(1)
        assert message == "请选择操作的行"
        assert not sched.has_fail_message()

    @allure.story("添加命令成功")
    # @pytest.mark.run(order=1)
    def test_sched_addcommandsuccess(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage

        # 选中命令点击添加
        addul1 = driver.find_elements(
            By.XPATH,
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul',
        )
        # 第一个命令 xpth
        command = '//div[@class="command-select-list"]/div[1]//span[last()]'
        sched.click_button(command)
        command_text = sched.get_find_element_xpath(command)

        element = driver.find_element(
            By.XPATH, '//span[text()="33"]/ancestor::span/preceding-sibling::span'
        )
        driver.execute_script("arguments[0].scrollIntoView();", element)

        # 选中33方案
        sched.click_button(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/span[2]'
        )
        driver.execute_script("window.scrollTo(0, 0);")
        sched.click_add_commandbutton()
        sched.click_save_button()
        addul2 = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul[1]',
                )
            )
        )
        # 判断添加前列表为空 ，添加后命令相同
        sleep(1)
        assert len(addul1) == 0 and addul2.text == command_text.text
        assert not sched.has_fail_message()

    @allure.story("删除命令成功")
    # @pytest.mark.run(order=1)
    def test_sched_delcommandsuccess(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage

        while True:
            sleep(1)
            addul1 = driver.find_elements(
                By.XPATH,
                '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul[1]//span[2]',
            )
            if not addul1:
                break  # 没有找到元素时退出循环
                # 存在元素，点击删除按钮
            element = driver.find_element(
                By.XPATH, '//span[text()="33"]/ancestor::span/preceding-sibling::span'
            )
            driver.execute_script("arguments[0].scrollIntoView();", element)
            addul1[0].click()
            driver.execute_script("window.scrollTo(0, 0);")
            sched.click_del_commandbutton()
            sched.click_ok_schedbutton()

        # 再次确认，元素已删除
        sched.click_save_button()
        addul1_after = driver.find_elements(
            By.XPATH,
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul',
        )
        sleep(1)
        assert len(addul1_after) == 0
        assert not sched.has_fail_message()

    @allure.story("添加2个命令成功")
    # @pytest.mark.run(order=1)
    def test_sched_addcommandsuccess2(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage

        # 选中命令点击添加
        addul1 = driver.find_elements(
            By.XPATH,
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul',
        )
        # 第一个命令 xpth
        command = '//div[@class="command-select-list"]/div/span[last()]'
        command_text = driver.find_elements(By.XPATH, command)
        command_text[0].click()

        element = driver.find_element(
            By.XPATH, '//span[text()="33"]/ancestor::span/preceding-sibling::span'
        )
        driver.execute_script("arguments[0].scrollIntoView();", element)

        # 选中33方案
        sched.click_button(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/span[2]'
        )
        driver.execute_script("window.scrollTo(0, 0);")
        sched.click_add_commandbutton()

        # 添加第二个命令
        command_text[1].click()
        sched.click_add_commandbutton()

        sched.click_save_button()
        addul2 = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                # 查找第一个命令
                (
                    By.XPATH,
                    '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul[1]',
                )
            )
        )
        addul3 = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                # 查找第二个命令
                (
                    By.XPATH,
                    '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul[2]',
                )
            )
        )
        sleep(1)
        # 判断刚开始的命令为0，并且添加的两个命令名称都相等
        assert (
            len(addul1) == 0
            and addul2.text == command_text[0].text
            and addul3.text == command_text[1].text
        )
        assert not sched.has_fail_message()

    @allure.story("向上移动命令")
    # @pytest.mark.run(order=1)
    def test_sched_upcommand(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage

        sleep(3)
        command = sched.get_find_element_xpath(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul[2]//span[2]'
        ).text

        element = driver.find_element(
            By.XPATH, '//span[text()="33"]/ancestor::span/preceding-sibling::span'
        )
        driver.execute_script("arguments[0].scrollIntoView();", element)

        # 选中第二个命令
        sched.click_button(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul[2]//span[2]'
        )
        driver.execute_script("window.scrollTo(0, 0);")
        sched.click_up_commandbutton()
        sched.click_save_button()
        sleep(1)
        after_command = sched.get_find_element_xpath(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul[1]//span[2]'
        ).text
        assert command == after_command
        assert not sched.has_fail_message()

    @allure.story("向下移动命令")
    # @pytest.mark.run(order=1)
    def test_sched_downcommand(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sleep(3)
        command = sched.get_find_element_xpath(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul[1]//span[2]'
        ).text
        # 选中第一个命令
        sched.click_button(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul[1]//span[2]'
        )
        driver.execute_script("window.scrollTo(0, 0);")
        sched.click_down_commandbutton()
        sched.click_save_button()
        sleep(2)
        after_command = sched.get_find_element_xpath(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul[2]//span[2]'
        ).text
        assert command == after_command
        assert not sched.has_fail_message()

    @allure.story("删除刚才添加的方案")
    # @pytest.mark.run(order=1)
    def test_sched_delsched2(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = '33'
        # 选中为33的方案
        sched.click_button(
            f'//div[contains(@class,"ivu-radio-group-button")]/label[text()="{name}"]'
        )
        sched.click_del_schedbutton()  # 点击删除
        sched.click_button('//div[@class="ivu-modal-confirm"]//span[text()="确定"]')

        # 点击保存
        sched.click_save_button()
        ele = driver.find_elements(
            By.XPATH,
            f'//div[contains(@class,"ivu-radio-group-button")]/label[text()="{name}"]',
        )
        assert len(ele) == 0
        assert not sched.has_fail_message()

    @allure.story("shift多选命令成功")
    # @pytest.mark.run(order=1)
    def test_sched_addshiftCommand(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.click_add_schedbutton()  # 点击添加方案
        name = "shiftCommand"
        sched.enter_texts(
            '//label[text()="名称"]/following-sibling::div//input', f"{name}"
        )
        sleep(1)
        sched.click_name_ok()  # 点击确定
        sleep(1)
        sched.click_save_button()  # 点击保存
        sleep(1)

        element = driver.find_element(
            By.XPATH, f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span'
        )
        driver.execute_script("arguments[0].scrollIntoView();", element)
        sleep(2)
        sched.click_button(
            f'//span[text()="{name}"]/ancestor::span'
        )
        elements = ['//div[@class="command-select-list"]/div[1]//span[last()]',
                    '//div[@class="command-select-list"]/div[6]//span[last()]']
        sched.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = sched.get_find_element_xpath(elements[1])
        ActionChains(driver).key_down(Keys.SHIFT).click(cell2).key_up(Keys.SHIFT).perform()
        sleep(1)
        sched.click_add_commandbutton()
        sched.click_save_button()
        sched.right_refresh_1('计划方案管理')

        # 判断下拉框为打开还是关闭
        sleep(1)
        sel = sched.get_find_element_xpath(
            f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span'
        )
        if "ivu-tree-arrow-open" not in sel.get_attribute("class"):
            sched.click_button(f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span')

        addtext = sched.get_find_element_xpath(
            f'//div[contains(@class,"ivu-radio-group-button")]/label[text()="{name}"]'
        )
        addtext1 = sched.get_find_element_xpath(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/span[2]'
        )
        addul = driver.find_elements(
            By.XPATH,
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul',
        )
        assert addtext.text == name and addtext1.text == name and len(addul) == 6
        assert not sched.has_fail_message()

    @allure.story("ctrl多选命令成功")
    # @pytest.mark.run(order=1)
    def test_sched_addctrlCommand(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.click_add_schedbutton()  # 点击添加方案
        name = "ctrlCommand"
        sched.enter_texts(
            '//label[text()="名称"]/following-sibling::div//input', f"{name}"
        )
        sleep(1)
        sched.click_name_ok()  # 点击确定
        sleep(1)
        sched.click_save_button()  # 点击保存
        sleep(1)

        element = driver.find_element(
            By.XPATH, f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span'
        )
        driver.execute_script("arguments[0].scrollIntoView();", element)
        sleep(2)
        sched.click_button(
            f'//span[text()="{name}"]/ancestor::span'
        )
        elements = ['//div[@class="command-select-list"]/div[1]//span[last()]',
                    '//div[@class="command-select-list"]/div[6]//span[last()]']
        sched.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = sched.get_find_element_xpath(elements[1])
        ActionChains(driver).key_down(Keys.CONTROL).click(cell2).key_up(Keys.CONTROL).perform()
        sleep(1)
        sched.click_add_commandbutton()
        sched.click_save_button()
        sched.right_refresh_1('计划方案管理')

        # 判断下拉框为打开还是关闭
        sleep(1)
        sel = sched.get_find_element_xpath(
            f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span'
        )
        if "ivu-tree-arrow-open" not in sel.get_attribute("class"):
            sched.click_button(f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span')

        addtext = sched.get_find_element_xpath(
            f'//div[contains(@class,"ivu-radio-group-button")]/label[text()="{name}"]'
        )
        addtext1 = sched.get_find_element_xpath(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/span[2]'
        )
        addul = driver.find_elements(
            By.XPATH,
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul',
        )
        assert addtext.text == name and addtext1.text == name and len(addul) == 2
        assert not sched.has_fail_message()

    @allure.story("添加复制测试方案成功")
    # @pytest.mark.run(order=1)
    def test_sched_addrepeatsuccess1(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage

        sched.click_add_schedbutton()  # 点击添加方案
        name = "排产方案(订单级)复制"
        sched.enter_texts(
            '//label[text()="名称"]/following-sibling::div//input', f"{name}"
        )
        sched.click_button('//div[label[text()="创建方式"]]//label[text()="预设标准命令"]')
        sleep(1)
        sched.click_name_ok()  # 点击确定
        sleep(1)
        sched.click_save_button()  # 点击保存
        sleep(1)

        element = driver.find_element(
            By.XPATH, f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span'
        )
        driver.execute_script("arguments[0].scrollIntoView();", element)

        # 判断下拉框为打开还是关闭
        sleep(1)
        sel = sched.get_find_element_xpath(
            f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span'
        )
        if "ivu-tree-arrow-open" not in sel.get_attribute("class"):
            sched.click_button(f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span')

        addtext = sched.get_find_element_xpath(
            f'//div[contains(@class,"ivu-radio-group-button")]/label[text()="{name}"]'
        )
        addtext1 = sched.get_find_element_xpath(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/span[2]'
        )
        addul = driver.find_elements(
            By.XPATH,
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul',
        )
        assert addtext.text == name and addtext1.text == name and len(addul) > 0
        assert not sched.has_fail_message()

    @allure.story("属性设置-按分派规则顺序排列选择成功")
    # @pytest.mark.run(order=1)
    def test_sched_attribute1(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        driver.refresh()
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击下拉框
        sched.click_button('//div[span[text()="按分派规则顺序排列"]]/following-sibling::div')
        sched.click_button(
            '//div[span[text()="按分派规则顺序排列"]]/following-sibling::div//ul[2]/li[2]'
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="按分派规则顺序排列"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="按分派规则顺序排列"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.right_refresh('计划方案管理')
        assert before_input == after_input == "是"
        assert not sched.has_fail_message()

    @allure.story("属性设置-分割工作靠拢在一起")
    # @pytest.mark.run(order=1)
    def test_sched_attribute2(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击下拉框
        sched.click_button('//div[span[text()="分割工作靠拢在一起"]]/following-sibling::div')
        sched.click_button(
            '//div[span[text()="分割工作靠拢在一起"]]/following-sibling::div//ul[2]/li[1]'
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分割工作靠拢在一起"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分割工作靠拢在一起"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.right_refresh('计划方案管理')
        assert before_input == after_input == "是"
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派方法")
    # @pytest.mark.run(order=1)
    def test_sched_attribute3(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击下拉框
        sched.click_button('//div[span[text()="分派方法"]]/following-sibling::div')
        sched.click_button(
            '//div[span[text()="分派方法"]]/following-sibling::div//ul[2]/li[2]'
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派方法"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分派方法"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.right_refresh('计划方案管理')
        assert before_input == after_input == "无限能力"
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派方向")
    # @pytest.mark.run(order=1)
    def test_sched_attribute4(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击下拉框
        sched.click_button('//div[span[text()="分派方向"]]/following-sibling::div')
        sched.click_button(
            '//div[span[text()="分派方向"]]/following-sibling::div//ul[2]/li[3]'
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派方向"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分派方向"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.right_refresh('计划方案管理')
        assert before_input == after_input == "逆方向"
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派规则-降序")
    # @pytest.mark.run(order=1)
    def test_sched_rule1(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="分派规则"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sleep(2)
        sched.click_button('//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-add"]')
        sleep(2)
        ele = sched.get_find_element_xpath(
            '(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[1]'
        )
        ele.send_keys(Keys.CONTROL, "a")
        ele.send_keys(Keys.DELETE)

        ele = driver.find_elements(
            By.XPATH,
            '//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"]',
        )
        ele[0].click()
        sched.click_button('//li[text()="订单优先度"]')
        sele_text1 = ele[0].get_attribute("value")
        ele[1].click()
        sched.click_button('//li[text()="降序"]')
        sele_text2 = ele[1].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        sched.right_refresh('计划方案管理')
        assert (
            before_input == after_input and 'ME.Order.Priority,d' in before_input
            and sele_text1 == "订单优先度"
            and sele_text2 == "降序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派规则-升序")
    # @pytest.mark.run(order=1)
    def test_sched_rule2(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="分派规则"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        ele = sched.get_find_element_xpath(
            '(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[1]'
        )
        ele.send_keys(Keys.CONTROL, "a")
        ele.send_keys(Keys.DELETE)

        ele = driver.find_elements(
            By.XPATH,
            '//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"]',
        )
        ele[0].click()
        sched.click_button('//li[text()="订单优先度"]')
        sele_text1 = ele[0].get_attribute("value")
        ele[1].click()
        sched.click_button('//li[text()="升序"]')
        sele_text2 = ele[1].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        sched.right_refresh('计划方案管理')
        assert (
            before_input == after_input and 'ME.Order.Priority,a' in before_input
            and sele_text1 == "订单优先度"
            and sele_text2 == "升序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派规则-添加分派规则表达式")
    # @pytest.mark.run(order=1)
    def test_sched_rule3(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="分派规则"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sched.click_button('//button[@title="添加"]')
        sched.wait_for_loading_to_disappear()
        sched.click_button('(//div[text()=" 高级 "])[1]')
        # 首先，定位到你想要双击的元素
        element_to_double_click = driver.find_element(
            By.XPATH, '//span[text()="绝对值函数"]'
        )
        # 创建一个 ActionChains 对象
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element_to_double_click).perform()
        sched.click_button(
            '//div[@class="vxe-modal--box" and .//div[text()="代码设计器"]]//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sched.enter_texts('//div[@class="ivu-form-item" and  ./label[text()="名称"]]//input', '策略方案自定义123')
        sched.click_button('//div[@class="vxe-modal--box" and  .//label[text()="名称"]]//span[text()="确定"]')
        message = sched.get_find_message()
        assert message == "保存成功"
        sched.click_button('//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-add"]')

        ele = driver.find_elements(
            By.XPATH,
            '//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"]',
        )
        ele[2].click()
        sched.click_button('(//li[text()="策略方案自定义123"])[last()]')
        sele_text1 = ele[2].get_attribute("value")
        ele[3].click()
        sched.click_button('(//li[text()="升序"])[last()]')
        sele_text2 = ele[3].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        sched.right_refresh('计划方案管理')
        assert (
                before_input == after_input and 'Abs(-1),a' in before_input
                and sele_text1 == "策略方案自定义123"
                and sele_text2 == "升序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派规则-修改分派规则表达式")
    # @pytest.mark.run(order=1)
    def test_sched_rule4(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="分派规则"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sched.click_button('(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[3]')
        sleep(0.5)
        sched.click_button('(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[3]')
        sched.click_button('//button[@title="编辑"]')
        sched.wait_for_loading_to_disappear()
        sched.click_button('(//div[text()=" 高级 "])[1]')
        # 首先，定位到你想要双击的元素
        element_to_double_click = driver.find_element(
            By.XPATH, '//span[text()="绝对值函数"]'
        )
        # 创建一个 ActionChains 对象
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element_to_double_click).perform()
        sched.click_button(
            '//div[@class="vxe-modal--box" and .//div[text()="代码设计器"]]//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        message = sched.get_find_message()
        assert message == "保存成功"
        ele = driver.find_elements(
            By.XPATH,
            '//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"]',
        )
        sele_text1 = ele[2].get_attribute("value")
        sele_text2 = ele[3].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        assert (
                before_input and 'Abs(-1)Abs(-1),a' in before_input
                and sele_text1 == "策略方案自定义123"
                and sele_text2 == "升序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派规则-往上移动表达式")
    # @pytest.mark.run(order=1)
    def test_sched_rule5(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 点击对话框
        sched.click_button(
            '//div[span[text()="分派规则"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sched.click_button(
            '(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[3]')
        sleep(0.5)
        sched.click_button(
            '(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[3]')
        sched.click_button('//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-arrow-up"]')

        ele = driver.find_elements(
            By.XPATH,
            '//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"]',
        )
        sele_text1 = ele[0].get_attribute("value")
        sele_text2 = ele[1].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        sched.right_refresh('计划方案管理')
        assert (
                before_input == after_input and 'Abs(-1)Abs(-1),a;ME.Order.Priority,a' in before_input
                and sele_text1 == "策略方案自定义123"
                and sele_text2 == "升序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派规则-往下移动表达式")
    # @pytest.mark.run(order=1)
    def test_sched_rule6(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="分派规则"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sched.click_button(
            '(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[1]')
        sleep(0.5)
        sched.click_button(
            '(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[1]')
        sched.click_button(
            '//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-arrow-down"]')

        ele = driver.find_elements(
            By.XPATH,
            '//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"]',
        )
        sele_text1 = ele[2].get_attribute("value")
        sele_text2 = ele[3].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        assert (
                before_input and 'ME.Order.Priority,a;Abs(-1)Abs(-1),a' in before_input
                and sele_text1 == "策略方案自定义123"
                and sele_text2 == "升序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派规则-删除表达式成功")
    # @pytest.mark.run(order=1)
    def test_sched_rule7(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 点击对话框
        sched.click_button(
            '//div[span[text()="分派规则"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sched.click_button(
            '(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[1]')
        sleep(0.5)
        sched.click_button(
            '(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[1]')
        sched.click_button(
            '//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-close"]')
        sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(1)
        sched.click_button(
            '(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[1]')
        sleep(0.5)
        sched.click_button(
            '(//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="ivu-select-input"])[1]')
        sched.click_button(
            '//div[text()="分派规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-close"]')
        sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(1)
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分派规则"]]/following-sibling::div//p'
        ).text
        sched.right_refresh('计划方案管理')
        assert (
                'ME.Order.Priority,a' not in before_input and ';Abs(-1)Abs(-1),a' not in before_input
                and before_input == after_input
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-不填写数据不允许提交")
    # @pytest.mark.run(order=1)
    def test_sched_rule8(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="分派规则"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )

        # 点击添加
        sched.click_button('(//i[@class="ivu-icon ivu-icon-md-add"])[2]')

        sched.click_ok_button()
        message = sched.get_error_message()
        # 检查元素是否包含子节点
        sleep(1)
        sched.click_button('(//div[@class="vxe-modal--footer"]//span[text()="取消"])[last()]')
        sleep(1)
        sched.right_refresh('计划方案管理')
        assert message == "请把信息填写完整"
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派失败时(资源锁定制约)")
    # @pytest.mark.run(order=1)
    def test_sched_dispatchfailed1(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击下拉框
        sched.click_button(
            '//div[span[text()="分派失败时(资源锁定制约)"]]/following-sibling::div'
        )
        sched.click_button(
            '//div[span[text()="分派失败时(资源锁定制约)"]]/following-sibling::div//ul[2]/li[2]'
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派失败时(资源锁定制约)"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分派失败时(资源锁定制约)"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.right_refresh('计划方案管理')
        assert before_input == after_input == '忽视制约'
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派失败时(最大移动时间制约)")
    # @pytest.mark.run(order=1)
    def test_sched_dispatchfailed2(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击下拉框
        sched.click_button(
            '//div[span[text()="分派失败时(最大移动时间制约)"]]/following-sibling::div'
        )
        sched.click_button(
            '//div[span[text()="分派失败时(最大移动时间制约)"]]/following-sibling::div//ul[2]/li[2]'
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派失败时(最大移动时间制约)"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分派失败时(最大移动时间制约)"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.right_refresh('计划方案管理')
        assert before_input == after_input == '忽视制约'
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派停止条件式")
    # @pytest.mark.run(order=1)
    def test_sched_dispatchstopped(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="分派停止条件式"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )

        # 点击添加
        sched.click_button('//div[text()=" 标准登录 "]')
        element = sched.get_find_element_xpath(
            '//span[text()="大前个工序分派的主资源为A"]'
        )
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element).perform()

        sched.click_ok_button()
        ele = sched.finds_elements(By.XPATH, '//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        if len(ele) == 1:
            sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派停止条件式"]]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分派停止条件式"]]/following-sibling::div//p'
        ).text
        sched.right_refresh('计划方案管理')
        assert "ME.PrevOperation[1].PrevOperation[1].IsAssigned!='0'&&ME.PrevOperation[1].PrevOperation[1].OperationMainRes=='A'" in before_input == after_input
        assert not sched.has_fail_message()

    @allure.story("属性设置-分派资源")
    # @pytest.mark.run(order=1)
    def test_sched_allocateresources(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击下拉框
        sched.click_button('//div[span[text()="分派资源"]]/following-sibling::div')
        sched.click_button(
            '//div[span[text()="分派资源"]]/following-sibling::div//ul[2]/li[2]'
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="分派资源"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="分派资源"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.right_refresh('计划方案管理')
        assert before_input == after_input == '优先资源'
        assert not sched.has_fail_message()

    @allure.story("属性设置-更新关联/补充订单")
    # @pytest.mark.run(order=1)
    def test_sched_order(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击下拉框
        sched.click_button('//div[span[text()="更新关联/补充订单"]]/following-sibling::div')
        sched.click_button(
            '//div[span[text()="更新关联/补充订单"]]/following-sibling::div//ul[2]/li[2]'
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="更新关联/补充订单"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="更新关联/补充订单"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.right_refresh('计划方案管理')
        assert before_input == after_input == '是'
        assert not sched.has_fail_message()

    @allure.story("属性设置-工作临时固定")
    # @pytest.mark.run(order=1)
    def test_sched_work(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击下拉框
        sched.click_button('//div[span[text()="工作临时固定"]]/following-sibling::div')
        sched.click_button(
            '//div[span[text()="工作临时固定"]]/following-sibling::div//ul[2]/li[2]'
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="工作临时固定"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="工作临时固定"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.right_refresh('计划方案管理')
        assert before_input == after_input == '分派结束工作'
        assert not sched.has_fail_message()

    @allure.story("属性设置-忽视未分派的前后工序的工作")
    # @pytest.mark.run(order=1)
    def test_sched_neglectingwork(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击下拉框
        sched.click_button(
            '//div[span[text()="忽视未分派的前后工序的工作"]]/following-sibling::div'
        )
        sched.click_button(
            '//div[span[text()="忽视未分派的前后工序的工作"]]/following-sibling::div//ul[2]/li[2]'
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="忽视未分派的前后工序的工作"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="忽视未分派的前后工序的工作"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.right_refresh('计划方案管理')
        assert before_input == after_input == '是'
        assert not sched.has_fail_message()

    @allure.story("属性设置-启用原料库存制约")
    # @pytest.mark.run(order=1)
    def test_sched_restrict(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击下拉框
        sched.click_button('//div[span[text()="启用原料库存制约"]]/following-sibling::div')
        sched.click_button(
            '//div[span[text()="启用原料库存制约"]]/following-sibling::div//ul[2]/li[2]'
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="启用原料库存制约"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="启用原料库存制约"]]/following-sibling::div//input/following-sibling::div/input'
        ).get_attribute("value")
        sched.right_refresh('计划方案管理')
        assert before_input == after_input == '是'
        assert not sched.has_fail_message()

    @allure.story("属性设置-筛选工作")
    # @pytest.mark.run(order=1)
    def test_sched_screeningwork(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="筛选工作"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )

        # 点击添加
        sched.click_button('//div[text()=" 标准登录 "]')

        element = sched.get_find_element_xpath('//span[text()="订单规格1等于‘A’"]')
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element).perform()

        sched.click_ok_button()
        ele = sched.finds_elements(By.XPATH, '//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        if len(ele) == 1:
            sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="筛选工作"]]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="筛选工作"]]/following-sibling::div//p'
        ).text
        sched.right_refresh('计划方案管理')
        assert before_input == after_input
        assert "ME.Order.Spec1=='A'" in before_input
        assert not sched.has_fail_message()

    @allure.story("属性设置-筛选订单")
    # @pytest.mark.run(order=1)
    def test_sched_filterorders(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="筛选订单"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )

        # 点击添加
        sched.click_button('//div[text()=" 标准登录 "]')

        element = sched.get_find_element_xpath('//span[text()="采购订单"]')
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element).perform()

        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="筛选订单"]]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="筛选订单"]]/following-sibling::div//p'
        ).text
        sched.right_refresh('计划方案管理')
        assert before_input == after_input
        assert "ME.Order_Type=='P'" in before_input
        assert not sched.has_fail_message()

    @allure.story("属性设置-适用组合设置时间的设定，锁定订单间关联，越过分派结束时刻时，越过分派开始时刻时，越过最早开始时刻时，越过最迟结束时刻时，允许工作分割")
    # @pytest.mark.run(order=1)
    def test_sched_menu_options(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击数字框
        lists = ['适用组合设置时间的设定', '锁定订单间关联', '越过分派结束时刻时', '越过分派开始时刻时', '越过最早开始时刻时', '越过最迟结束时刻时', '允许工作分割', '制造时间计算']
        sched.select_menu_options(lists)
        before_input = sched.get_input_values(lists)
        sched.get_after_value(name)
        after_input = sched.get_input_values(lists)
        sched.right_refresh('计划方案管理')
        assert before_input == after_input and after_input == ['否', '是', '忽视', '忽视', '忽视', '忽视', '是、限于订单展开', '最长时间的资源']
        assert all(after_input)
        assert not sched.has_fail_message()

    @allure.story("属性设置-严格遵守后资源制约-开关开启")
    # @pytest.mark.run(order=1)
    def test_sched_resourceconstraints1(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击开关
        ele = sched.get_find_element_xpath(
            '//div[span[text()="严格遵守后资源制约"]]/following-sibling::div//span[1]'
        )
        if ele.get_attribute("class") == "ivu-switch ivu-switch-default":
            sched.click_button(
                '//div[span[text()="严格遵守后资源制约"]]/following-sibling::div//span[1]'
            )
        sleep(1)
        # 获取输入框数据
        before_class = sched.get_find_element_xpath(
            '//div[span[text()="严格遵守后资源制约"]]/following-sibling::div//span[1]'
        ).get_attribute("class")
        sched.get_after_value(name)
        after_class = sched.get_find_element_xpath(
            '//div[span[text()="严格遵守后资源制约"]]/following-sibling::div//span[1]'
        ).get_attribute("class")
        sched.right_refresh('计划方案管理')
        assert before_class == after_class
        assert (
            before_class
            == "ivu-switch ivu-switch-checked ivu-switch-default"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-严格遵守后资源制约-开关关闭")
    # @pytest.mark.run(order=1)
    def test_sched_resourceconstraints2(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击开关
        ele = sched.get_find_element_xpath(
            '//div[span[text()="严格遵守后资源制约"]]/following-sibling::div//span[1]'
        )
        if (
            ele.get_attribute("class")
            == "ivu-switch ivu-switch-checked ivu-switch-default"
        ):
            sched.click_button(
                '//div[span[text()="严格遵守后资源制约"]]/following-sibling::div//span[1]'
            )

        # 获取输入框数据
        before_class = sched.get_find_element_xpath(
            '//div[span[text()="严格遵守后资源制约"]]/following-sibling::div//span[1]'
        ).get_attribute("class")
        sched.get_after_value(name)
        after_class = sched.get_find_element_xpath(
            '//div[span[text()="严格遵守后资源制约"]]/following-sibling::div//span[1]'
        ).get_attribute("class")
        sched.right_refresh('计划方案管理')
        assert before_class == after_class
        assert before_class == "ivu-switch ivu-switch-default"
        assert not sched.has_fail_message()

    @allure.story("属性设置-制造效率")
    # @pytest.mark.run(order=1)
    def test_sched_restrictnum(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击数字框
        sched.click_button(
            '//div[span[text()="制造效率"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )

        # 点击添加
        sched.click_button('//div[text()=" 高级 "]')

        element = sched.get_find_element_xpath('//span[text()="绝对值函数"]')
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element).perform()
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="制造效率"]]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="制造效率"]]/following-sibling::div//p'
        ).text
        sched.right_refresh('计划方案管理')
        assert before_input == after_input
        assert "Abs(-1)" in before_input
        assert not sched.has_fail_message()

    @allure.story("属性设置-新增资源选择策略")
    # @pytest.mark.run(order=1)
    def test_sched_add_resourcefailed(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="资源选择策略"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )

        # 点击策略
        sched.click_button('(//i[@class="ivu-icon ivu-icon-md-add"])[2]')
        # 点击确认
        sched.click_button(
            '(//div[@class="h-40px flex-justify-end flex-align-items-end b-t-s-d9e3f3"])[3]/button[1]'
        )

        message = sched.get_find_element_xpath('//div[@class="el-message el-message--error"]//p').get_attribute('innerText')
        sched.click_button(
            '(//div[@class="vxe-modal--footer"]//span[text()="取消"])[3]')
        sleep(1)
        sched.click_button(
            '(//div[@class="vxe-modal--footer"]//span[text()="取消"])[2]')
        # 检查元素是否包含子节点
        sleep(1)
        sched.right_refresh('计划方案管理')
        assert message == "请填写策略名称"
        assert not sched.has_fail_message()

    @allure.story("属性设置-新增资源选择策略")
    # @pytest.mark.run(order=1)
    def test_sched_add_resourcesuccess(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="资源选择策略"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )

        # 点击策略
        sched.click_button('(//i[@class="ivu-icon ivu-icon-md-add"])[2]')
        # 填写策略名称
        sleep(1)
        sched.enter_texts(
            '(//p[text()=" 策略名称 "])[1]/following-sibling::div//input', "策略名称111"
        )
        sched.click_button('//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请选择"]')
        sched.click_button('(//div[@class="flex-1 overflow-hidden"]//li[text()="负荷均衡化"])[last()]')
        sched.enter_texts('(//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请输入数字"])[last()]', '100')
        sched.click_button('(//div[@class="flex-1 overflow-hidden"]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-add"])[last()]')
        sleep(2)
        sched.click_button('//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请选择"]')
        sched.click_button('(//div[@class="flex-1 overflow-hidden"]//li[text()="后资源制约优先"])[last()]')
        sched.enter_texts('(//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请输入数字"])[last()]', '200')

        sched.click_button('(//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请输入数字"])[1]')
        sched.click_button('(//div[@class="flex-1 overflow-hidden"]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-close"])[last()]')
        sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')

        num = sched.get_find_element_xpath('(//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请输入数字"])[last()]').get_attribute("value")
        assert num == "200"

        # 点击确认
        sched.click_button(
            '(//div[@class="h-40px flex-justify-end flex-align-items-end b-t-s-d9e3f3"])[3]/button[1]'
        )
        sleep(1)
        before_text = sched.get_find_element_xpath(
            '//div[@class="flex-1 p-r-10 overflow-auto"]/div[contains(text(), "策略名称111")]'
        ).get_attribute('innerText')
        sched.click_button('(//div[@class="h-40px flex-justify-end flex-align-items-end b-t-s-d9e3f3"])[2]//span[text()="确定"]')
        sched.get_after_value(name)
        sleep(1)
        # 点击对话框
        sched.click_button(
            '//div[span[text()="资源选择策略"]]/following-sibling::div//i'
        )

        after_text = sched.get_find_element_xpath(
            '//div[@class="flex-1 p-r-10 overflow-auto"]//div[contains(text(), "策略名称111")]'
        ).get_attribute("innerText")
        sched.click_button(
            '(//div[@class="vxe-modal--footer"]//span[text()="取消"])[2]')
        sched.right_refresh('计划方案管理')
        assert before_text == after_text == "策略名称111"
        assert not sched.has_fail_message()

    @allure.story("属性设置-新增资源选择策略-评估方案")
    # @pytest.mark.run(order=1)
    def test_sched_add_resourcesuccess1(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="资源选择策略"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )

        # 点击策略
        sched.click_button('(//i[@class="ivu-icon ivu-icon-md-add"])[2]')
        # 填写策略名称
        sleep(1)
        sched.enter_texts(
            '(//p[text()=" 策略名称 "])[2]/following-sibling::div//input', "策略名称222"
        )
        # 点击确认
        sched.click_button(
            '(//div[@class="h-40px flex-justify-end flex-align-items-end b-t-s-d9e3f3"])[3]/button[1]'
        )

        sched.click_button('//div[text()=" 策略名称222 "]')

        sched.click_button(
            '(//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请选择"])[1]'
        )
        sched.click_button('//li[text()="负荷均衡化"]')
        sched.click_button('(//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请输入数字"])[1]')
        sched.enter_texts('(//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请输入数字"])[1]', "1aQ!~_-1+=0.8")

        before_input_text = sched.get_find_element_xpath(
            '//div[@class="flex-1"]//input[@class="ivu-select-input"]'
        ).get_attribute("value")
        before_input_num = sched.get_find_element_xpath(
            '(//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请输入数字"])[1]'
        ).get_attribute("value")

        sched.click_button(
            '//div[@class="flex-1 overflow-hidden"]/following-sibling::div//button[@title="编辑"]')
        message = sched.get_error_message()
        assert message == "内部命令不允许修改"

        sched.click_button(
            '//div[@class="flex-1 overflow-hidden"]/following-sibling::div//button[@title="添加"]')
        sched.wait_for_loading_to_disappear()
        sched.click_button('(//div[text()=" 高级 "])[1]')
        # 首先，定位到你想要双击的元素
        element_to_double_click = driver.find_element(
            By.XPATH, '//span[text()="绝对值函数"]'
        )
        # 创建一个 ActionChains 对象
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element_to_double_click).perform()
        sched.click_button('//div[@class="vxe-modal--box" and .//div[text()="代码设计器"]]//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sched.enter_texts('//div[@class="ivu-form-item" and  ./label[text()="名称"]]//input', '策略方案自定义11')
        sched.click_button('//div[@class="vxe-modal--box" and  .//label[text()="名称"]]//span[text()="确定"]')
        message = sched.get_find_message()
        assert message == "保存成功"

        sched.click_button(
            '//div[@class="flex-1 overflow-hidden"]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-add"]')
        sched.click_button('//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请选择"]')
        sched.click_button('(//div[@class="flex-1 overflow-hidden"]//li[text()="策略方案自定义11"])[2]')
        sched.enter_texts('(//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请输入数字"])[2]', '200')

        sched.click_button('(//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请输入数字"])[2]')
        sched.click_button(
            '//div[@class="flex-1 overflow-hidden"]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-close"]')
        sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')

        sched.click_ok_button()

        input_after = sched.get_find_element_xpath(
            '//div[span[text()="资源选择策略"]]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        # 点击对话框
        sched.click_button(
            '//div[span[text()="资源选择策略"]]/following-sibling::div//i'
        )
        sched.click_button('//div[text()=" 策略名称222 "]')
        after_input_text = sched.get_find_element_xpath(
            '//div[@class="flex-1"]//input[@class="ivu-select-input"]'
        ).get_attribute("value")
        after_input_num = sched.get_find_element_xpath(
            '(//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请输入数字"])[1]'
        ).get_attribute("value")
        sched.click_button(
            '(//div[@class="vxe-modal--footer"]//span[text()="取消"])[2]')
        sleep(1)
        sched.right_refresh('计划方案管理')
        assert (
            before_input_text == after_input_text == "负荷均衡化"
            and before_input_num == after_input_num == "110.8"
            and input_after == "(集合)"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-新增资源选择策略-不允许命名一致")
    # @pytest.mark.run(order=1)
    def test_sched_add_resourcefail(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="资源选择策略"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )

        # 点击策略
        sched.click_button('(//i[@class="ivu-icon ivu-icon-md-add"])[2]')
        # 填写策略名称
        sleep(1)
        sched.enter_texts(
            '(//p[text()=" 策略名称 "])[2]/following-sibling::div//input', "策略名称111"
        )
        # 点击确认
        sched.click_button(
            '(//div[@class="h-40px flex-justify-end flex-align-items-end b-t-s-d9e3f3"])[3]/button[1]'
        )
        message = sched.get_error_message()
        sched.click_button(
            '(//div[@class="vxe-modal--footer"]//span[text()="取消"])[3]')
        sleep(1)
        sched.click_button(
            '(//div[@class="vxe-modal--footer"]//span[text()="取消"])[2]')
        sched.right_refresh('计划方案管理')
        assert message == "不允许新增相同名称的策略"
        assert not sched.has_fail_message()

    @allure.story("属性设置-删除资源选择策略方案")
    # @pytest.mark.run(order=1)
    def test_sched_add_resourcedel(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[span[text()="资源选择策略"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sched.click_button('//div[text()=" 策略名称222 "]')

        # 点击策略
        sched.click_button('(//i[@class="ivu-icon ivu-icon-md-close"])[2]')
        sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        # 点击确认
        sched.click_button(
            '(//div[@class="vxe-modal--footer"]//span[text()="确定"])[2]')
        sleep(1)
        sched.get_after_value(name)
        sched.click_button(
            '//div[span[text()="资源选择策略"]]/following-sibling::div//i'
        )
        v = sched.finds_elements(By.XPATH, '//div[text()=" 策略名称222 "]')
        sched.click_button(
            '(//div[@class="vxe-modal--footer"]//span[text()="取消"])[2]')
        sleep(1)
        sched.right_refresh('计划方案管理')
        assert len(v) == 0
        assert not sched.has_fail_message()

    @allure.story("属性设置-启用资源区间控制-关闭，制造时间调整控制-开启，启用事件控制为工作前")
    # @pytest.mark.run(order=1)
    def test_sched_ResourceIntervalControl_close(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击开关
        ele1 = sched.get_find_element_xpath(
            '//div[span[text()="启用资源区间控制"]]/following-sibling::div//span[1]'
        )
        ele2 = sched.get_find_element_xpath(
            '//div[span[text()="制造时间调整控制"]]/following-sibling::div//span[1]'
        )
        if ele1.get_attribute("class") != "ivu-switch ivu-switch-default":
            sched.click_button(
                '//div[span[text()="启用资源区间控制"]]/following-sibling::div//span[1]'
            )
        if ele2.get_attribute("class") == "ivu-switch ivu-switch-default":
            sched.click_button(
                '//div[span[text()="制造时间调整控制"]]/following-sibling::div//span[1]'
            )

        sleep(1)
        # 获取输入框数据
        before_class1 = sched.get_find_element_xpath(
            '//div[span[text()="启用资源区间控制"]]/following-sibling::div//span[1]'
        ).get_attribute("class")
        before_class2 = sched.get_find_element_xpath(
            '//div[span[text()="制造时间调整控制"]]/following-sibling::div//span[1]'
        ).get_attribute("class")
        sched.get_after_value(name)
        after_class1 = sched.get_find_element_xpath(
            '//div[span[text()="启用资源区间控制"]]/following-sibling::div//span[1]'
        ).get_attribute("class")
        after_class2 = sched.get_find_element_xpath(
            '//div[span[text()="制造时间调整控制"]]/following-sibling::div//span[1]'
        ).get_attribute("class")
        sched.right_refresh('计划方案管理')
        assert before_class1 == after_class1 and before_class2 == after_class2
        assert (
                before_class1
                == "ivu-switch ivu-switch-default" and before_class2
                == "ivu-switch ivu-switch-checked ivu-switch-default"
        )
        assert not sched.has_fail_message()

    @allure.story("添加分派前工作属性编辑和分派后工作属性编辑表达式")
    # @pytest.mark.run(order=1)
    def test_sched_property_editing(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击开关
        sched.click_property_editing('分派前工作属性编辑')
        sched.click_property_editing('分派后工作属性编辑')
        sched.get_after_value(name)
        after_input1 = sched.get_find_element_xpath(
            '//div[span[text()="分派前工作属性编辑"]]/following-sibling::div//p'
        ).text
        after_input2 = sched.get_find_element_xpath(
            '//div[span[text()="分派后工作属性编辑"]]/following-sibling::div//p'
        ).text

        sched.right_refresh('计划方案管理')
        assert "Abs(-1)" in after_input1 and "Abs(-1)" in after_input2
        assert not sched.has_fail_message()

    @allure.story("删除分派前工作属性编辑和分派后工作属性编辑表达式")
    # @pytest.mark.run(order=1)
    def test_sched_property_editing(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击开关
        sched.del_property_editing('分派前工作属性编辑')
        sched.del_property_editing('分派后工作属性编辑')
        sched.get_after_value(name)
        after_input1 = sched.get_find_element_xpath(
            '//div[span[text()="分派前工作属性编辑"]]/following-sibling::div//p'
        ).text
        after_input2 = sched.get_find_element_xpath(
            '//div[span[text()="分派后工作属性编辑"]]/following-sibling::div//p'
        ).text

        sched.right_refresh('计划方案管理')
        assert after_input1 == after_input2 == ''
        assert not sched.has_fail_message()

    @allure.story("属性设置-时间属性-分派开始时间")
    # @pytest.mark.run(order=1)
    def test_sched_starttime(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        sched.click_time_sched()
        # 点击分派开始时间对话框
        sched.click_button(
            '//div[span[text()="分派开始时间"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        )
        sched.click_button('//div[text()=" 标准登录 "]')
        ele = sched.get_find_element_xpath(
            '//span[text()="收集的工作中最早的开始时刻"]'
        )
        action = ActionChains(driver)
        action.double_click(ele).perform()
        sleep(1)
        sched.click_ok_button()
        ele = sched.finds_elements(By.XPATH, '//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        if len(ele) == 1:
            sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(2)
        before_div_text = sched.get_find_element_xpath(
            '//div[span[text()="分派开始时间"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        ).text
        sched.get_after_value(name)
        sched.click_time_sched()
        after_div_text = sched.get_find_element_xpath(
            '//div[span[text()="分派开始时间"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        ).get_attribute("innerText")
        sched.right_refresh('计划方案管理')
        assert "Min(ME.Command_OperationList,TARGET.Work_StartTime)" in before_div_text == after_div_text
        assert not sched.has_fail_message()

    @allure.story("属性设置-时间属性-分派结束时间")
    # @pytest.mark.run(order=1)
    def test_sched_endtime(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        sched.click_time_sched()
        # 点击分派开始时间对话框
        sched.click_button(
            '//div[span[text()="分派结束时间"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        )
        sched.click_button('//div[text()=" 标准登录 "]')
        ele = sched.get_find_element_xpath(
            '//span[text()="收集的工作中最迟的结束时刻的次日"]'
        )
        action = ActionChains(driver)
        action.double_click(ele).perform()

        sched.click_ok_button()
        ele = sched.finds_elements(By.XPATH, '//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        if len(ele) == 1:
            sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(2)
        before_div_text = sched.get_find_element_xpath(
            '//div[span[text()="分派结束时间"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        ).text
        sched.get_after_value(name)
        sched.click_time_sched()
        after_div_text = sched.get_find_element_xpath(
            '//div[span[text()="分派结束时间"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        ).get_attribute("innerText")
        sched.right_refresh('计划方案管理')
        assert "Max(ME.Command_OperationList,TARGET.Work_EndTime)+1d" in before_div_text == after_div_text
        assert not sched.has_fail_message()

    @allure.story("属性设置-时间属性-用户指定最早开始时刻")
    # @pytest.mark.run(order=1)
    def test_sched_moststarttime(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        sched.click_time_sched()
        # 点击分派开始时间对话框
        sched.click_button(
            '//div[span[text()="用户指定最早开始时刻"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        )
        sched.click_button('//div[text()=" 标准登录 "]')
        ele = sched.get_find_element_xpath(
            '//span[text()="从第1个子工作的开始时间起5个小时后"]'
        )
        action = ActionChains(driver)
        action.double_click(ele).perform()

        sched.click_ok_button()
        ele = sched.finds_elements(By.XPATH, '//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        if len(ele) == 1:
            sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(2)
        before_div_text = sched.get_find_element_xpath(
            '//div[span[text()="用户指定最早开始时刻"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        ).text
        sched.get_after_value(name)
        sched.click_time_sched()
        after_div_text = sched.get_find_element_xpath(
            '//div[span[text()="用户指定最早开始时刻"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        ).get_attribute("innerText")
        sched.right_refresh('计划方案管理')
        assert "ME.Parent.Work_StartTime+5h" in before_div_text == after_div_text
        assert not sched.has_fail_message()

    @allure.story("属性设置-时间属性-用户指定最迟结束时刻")
    # @pytest.mark.run(order=1)
    def test_sched_mostendtime(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        sched.click_time_sched()
        # 点击分派开始时间对话框
        sched.click_button(
            '//div[span[text()="用户指定最迟结束时刻"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        )
        sched.click_button('//div[text()=" 标准登录 "]')
        ele = sched.get_find_element_xpath(
            '//span[text()="从第1个子工作的开始时间起5个小时后"]'
        )
        action = ActionChains(driver)
        action.double_click(ele).perform()

        sched.click_ok_button()
        ele = sched.finds_elements(By.XPATH, '//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        if len(ele) == 1:
            sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(2)
        before_div_text = sched.get_find_element_xpath(
            '//div[span[text()="用户指定最迟结束时刻"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        ).text
        sched.get_after_value(name)
        sched.click_time_sched()
        after_div_text = sched.get_find_element_xpath(
            '//div[span[text()="用户指定最迟结束时刻"]]/following-sibling::div//div[@class="w-b-100 h-100 flex-alignItems-center cursor-pointer"]'
        ).get_attribute("innerText")
        sched.right_refresh('计划方案管理')
        assert "ME.Parent.Work_StartTime+5h" in before_div_text == after_div_text
        assert not sched.has_fail_message()

    @allure.story("属性设置-通用属性-修改方案代码名称成功")
    # @pytest.mark.run(order=1)
    def test_sched_general_updatecode(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        after_name = "排产方案(订单级)复制ABC"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        sched.click_general_sched()
        # 点击数字框
        ele = sched.get_find_element_xpath(
            '//div[span[text()="代码"]]/following-sibling::div//input'
        )
        ele.send_keys(Keys.CONTROL, "a")
        ele.send_keys(Keys.BACK_SPACE)
        sched.enter_texts(
            '//div[span[text()="代码"]]/following-sibling::div//input', after_name
        )
        sleep(1)
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="代码"]]/following-sibling::div//input'
        ).get_attribute("value")
        sched.get_after_value(after_name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="代码"]]/following-sibling::div//input'
        ).get_attribute("value")
        title = sched.finds_elements(By.XPATH, f'//div[@class="vxe-modal--header-title" and text()="{after_name} · 属性设置"]')
        sched.right_refresh('计划方案管理')
        left_title = sched.finds_elements(By.XPATH, f'//ul[@visible="visible"]//ul//span[text()="{after_name}"]')
        right_title = sched.finds_elements(By.XPATH, f'//div[contains(@class,"ivu-radio-group-button")]/label[text()="{after_name}"]')
        assert before_input == after_input == after_name
        assert len(title) == 1 and len(left_title) == 1 and len(right_title) == 1
        assert not sched.has_fail_message()

    @allure.story("属性设置-通用属性-修改方案字体颜色成功")
    # @pytest.mark.run(order=1)
    def test_sched_general_updatecolor(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制ABC"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        sched.click_general_sched()
        sched.click_button('//div[span[text()="字体颜色"]]/following-sibling::div//div[@class="plancommand-color-bar"]')
        ele = sched.get_find_element_xpath(
            '//div[@class="ivu-color-picker-confirm"]//input[@class="ivu-input ivu-input-small"]'
        )
        ele.send_keys(Keys.CONTROL, "a")
        ele.send_keys(Keys.BACK_SPACE)
        sleep(1.5)
        sched.enter_texts('//div[@class="ivu-color-picker-confirm"]//input[@class="ivu-input ivu-input-small"]', '#2D8CF0')
        ele.send_keys(Keys.ENTER)
        sleep(1)
        sched.click_button('//div[@class="ivu-color-picker-confirm"]//span[text()="确定"]')
        before_input = sched.get_find_element_xpath(
            '//div[span[text()="字体颜色"]]/following-sibling::div//div[@class="plancommand-color-bar"]'
        ).get_attribute("style")
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[span[text()="字体颜色"]]/following-sibling::div//div[@class="plancommand-color-bar"]'
        ).get_attribute("style")
        sched.right_refresh('计划方案管理')
        left_title = sched.get_find_element_xpath(f'//ul[@visible="visible"]//ul//span[text()="{name}"]').get_attribute("style")
        assert "rgb(45, 140, 240)" in left_title and "rgb(45, 140, 240)" in after_input and after_input == before_input
        assert not sched.has_fail_message()

    @allure.story("属性设置-通用属性-设置显示顺序成功")
    # @pytest.mark.run(order=1)
    def test_sched_general_displaySequence(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制ABC"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        sched.click_general_sched()
        ele = sched.get_find_element_xpath(
            '//div[span[text()="显示顺序"]]/following-sibling::div//input'
        )
        ele.send_keys(Keys.CONTROL, "a")
        ele.send_keys(Keys.BACK_SPACE)
        sched.enter_texts(
            '//div[span[text()="显示顺序"]]/following-sibling::div//input', '10'
        )
        sched.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[1]')
        sched.click_add_schedbutton()  # 点击添加方案
        sched.enter_texts(
            '//label[text()="名称"]/following-sibling::div//input', f"排产方案(订单级)复制ABCD"
        )
        sched.click_button('//div[label[text()="创建方式"]]//label[text()="预设标准命令"]')
        sleep(1)
        sched.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[last()]')  # 点击确定
        sleep(1)
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="排产方案(订单级)复制ABCD"]')
        sched.click_attribute_button()
        sched.click_general_sched()
        ele = sched.get_find_element_xpath(
            '//div[span[text()="显示顺序"]]/following-sibling::div//input'
        )
        ele.send_keys(Keys.CONTROL, "a")
        ele.send_keys(Keys.BACK_SPACE)
        sched.enter_texts(
            '//div[span[text()="显示顺序"]]/following-sibling::div//input', '9'
        )
        sched.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[1]')
        sched.click_save_button()  # 点击保存

        list_ = ["系统管理", "单元设置", "环境设置"]
        for v in list_:
            if v == "单元设置":
                ele = sched.get_find_element_xpath('//li[.//span[text()="单元设置"]]').get_attribute('aria-expanded')
                if ele != 'true':
                    sched.click_button('(//span[text()="单元设置"])[1]')
            else:
                sched.click_button(f'(//span[text()="{v}"])[1]')
        sleep(1)
        # 点击勾选框
        input_ele = sched.get_find_element_xpath('//label[text()=" 服务器"]/span')
        if input_ele.get_attribute("class") == "ivu-radio":
            sched.click_button('//label[text()=" 服务器"]/span')
            sleep(1)
            sched.click_button('//p[text()="保存"]')  # 点击保存

        list_ = ["计划运行", "计算工作台", "计划计算"]
        for v in list_:
            if v == "计算工作台":
                ele = sched.get_find_element_xpath('//li[.//span[text()="计算工作台"]]').get_attribute('aria-expanded')
                if ele != 'true':
                    sched.click_button('(//span[text()="计算工作台"])[1]')
            else:
                sched.click_button(f'(//span[text()="{v}"])[1]')

        # 等待 el-loading-spinner 消失
        WebDriverWait(driver, 10).until(
            EC.invisibility_of_element_located((By.CLASS_NAME, "el-loading-spinner"))
        )
        target = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//div[@class="vue-treeselect__control-arrow-container"]'))
        )
        element = driver.find_element(
            By.CSS_SELECTOR, ".schedulingSchemeSelect"
        )

        WebDriverWait(driver, 10).until(
            lambda d: "vue-treeselect--disabled" not in element.get_attribute("class")
        )
        sleep(3)
        target.click()
        element = sched.get_find_element_xpath('//div[@class="vue-treeselect__list"]/div[.//label[@title="排产方案(订单级)复制ABCD"]]/following-sibling::div//label').text
        list_ = ["计划运行", "方案管理", "计划方案管理"]
        for v in list_:
            sched.click_button(f'(//span[text()="{v}"])[1]')
        sched.right_refresh_1('计划方案管理')
        assert element == "排产方案(订单级)复制ABC"
        assert not sched.has_fail_message()

    @allure.story("添加复制测试方案，配置同步使用")
    # @pytest.mark.run(order=1)
    def test_sched_addrepeatsuccess2(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = [
            "排产方案(订单级)同步1",
            "排产方案(订单级)同步2",
            "排产方案(订单级)同步3",
        ]
        sched.add_copy_sched(name)
        eles = sched.finds_elements(By.XPATH, '//span[@class="ivu-tree-title"]')
        all_texts = [ele.text for ele in eles]
        sched.right_refresh_1('计划方案管理')
        assert all(n in all_texts for n in name), f"不是所有名称都存在。现有的元素: {all_texts}"
        assert not sched.has_fail_message()

    @allure.story("方案设置点击属性编辑点击不报错")
    # @pytest.mark.run(order=1)
    def test_sched_click1(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = [
            "方案属性设置点击不报错",
        ]
        ele = sched.finds_elements(By.XPATH, f'//label[text()="{name[0]}"]')
        if len(ele) == 0:
            sched.click_add_schedbutton()
            sched.enter_texts('//label[text()="名称"]/following-sibling::div//input', name[0])
            sched.click_button('//div[label[text()="创建方式"]]//label[text()="预设标准命令"]')
            sleep(1)
            sched.click_name_ok()  # 点击确定
            sched.click_save_button()  # 点击保存
        sched.right_refresh_1('计划方案管理')
        ele = sched.get_find_element_xpath(
            '//span[text()="计划方案库"]/ancestor::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                '//span[text()="计划方案库"]/ancestor::span/preceding-sibling::span'
            )
        sleep(1)
        sched.click_button(f'//span[@class="ivu-tree-title"][span[text()="{name[0]}"]]')
        sched.click_button('//div[@class="command-select-list"]/div/span[text()="属性编辑"]')
        sched.click_add_commandbutton()
        sleep(2)

        ele = sched.get_find_element_xpath(
            f'//span[text()="{name[0]}"]/ancestor::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                f'//span[text()="{name[0]}"]/ancestor::span/preceding-sibling::span'
            )
        sched.click_button(f'//span[span[text()="{name[0]}"]]/parent::li//ul//span[text()="属性编辑"]')
        sched.click_attribute_button()
        tabs = ['订单属性  ', '工作属性  ', '资源属性  ', '品目属性  ']  # None表示当前页

        for index, tab in enumerate(tabs, start=1):
            logging.info(f"\n========== 第 {index} 次：{tab.strip()} ==========")
            sched.click_button(f'//li[text()="{tab}"]')
            sleep(3)
            # 执行添加日历操作
            sched.click_button('//div[p[text()="对象属性设置"]]//i[@class="ivu-icon ivu-icon-md-add"]')
            sched.click_button('//div[p[text()="对象属性设置"]]//i[contains(@class,"ivu-input-icon")]')
            sched.wait_for_loading_to_disappear()
            xpath = '//span[normalize-space(.)="添加覆盖日历。"]'

            elements = driver.find_elements(By.XPATH, xpath)
            logging.info(f"目标元素数量：{len(elements)}")

            try:
                sleep(2)
                element = sched.get_find_element_xpath(xpath)
                logging.info("元素查找成功")

                # 在双击前检查元素是否已经失效
                logging.info(f"元素文本：{element.text}")
                logging.info(f"元素是否可见：{element.is_displayed()}")

                ActionChains(driver).double_click(element).perform()
                logging.info("双击成功")
            except StaleElementReferenceException:
                logging.info(f"第 {index} 次在双击前后出现元素失效")
                raise
            sleep(1)
            sched.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[last()]')
            ele = sched.finds_elements(By.XPATH, '//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
            if len(ele) == 1:
                sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')

        sched.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sched.click_save_button()
        ele = sched.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not sched.has_fail_message()

    @allure.story("方案设置点击属性编辑点击删除命令成功")
    # @pytest.mark.run(order=1)
    def test_sched_delclick1(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = [
            "方案属性设置点击不报错",
        ]
        sched.right_refresh_1('计划方案管理')
        ele = sched.get_find_element_xpath(
            '//span[text()="计划方案库"]/ancestor::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                '//span[text()="计划方案库"]/ancestor::span/preceding-sibling::span'
            )
        sleep(1)

        ele = sched.get_find_element_xpath(
            f'//span[text()="{name[0]}"]/ancestor::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                f'//span[text()="{name[0]}"]/ancestor::span/preceding-sibling::span'
            )
        sched.click_button(f'//span[span[text()="{name[0]}"]]/parent::li//ul//span[text()="属性编辑"]')
        sched.click_attribute_button()
        tabs = ['订单属性  ', '工作属性  ', '资源属性  ', '品目属性  ']  # None表示当前页

        for index, tab in enumerate(tabs, start=1):
            logging.info(f"\n========== 第 {index} 次：{tab.strip()} ==========")
            sched.click_button(f'//li[text()="{tab}"]')
            sleep(3)
            # 执行添加日历操作
            sched.click_button('//div[p[text()="对象属性设置"]]//input')
            sleep(1)
            sched.click_button('//div[p[text()="对象属性设置"]]//i[@class="ivu-icon ivu-icon-md-close"]')
            sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
            sleep(1)

        sched.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sched.click_save_button()
        ele = sched.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not sched.has_fail_message()

    @allure.story("方案设置点击删除数据点击不报错")
    # @pytest.mark.run(order=1)
    def test_sched_click2(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.right_refresh_1('计划方案管理')
        ele = sched.get_find_element_xpath(
            '//span[text()="计划方案库"]/ancestor::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                '//span[text()="计划方案库"]/ancestor::span/preceding-sibling::span'
            )
        sleep(1)
        name = [
            "方案属性设置点击不报错",
        ]
        ele = sched.finds_elements(By.XPATH, f'//label[text()="{name[0]}"]')
        if len(ele) == 0:
            sched.add_copy_sched(name)
        sched.click_button(f'//span[@class="ivu-tree-title"][span[text()="{name[0]}"]]')
        sched.click_button('//div[@class="command-select-list"]/div/span[text()="删除数据"]')
        sched.click_add_commandbutton()
        sleep(2)
        ele = sched.get_find_element_xpath(
            f'//span[text()="{name[0]}"]/ancestor::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                f'//span[text()="{name[0]}"]/ancestor::span/preceding-sibling::span'
            )
        sched.click_button(f'//span[span[text()="{name[0]}"]]/parent::li//ul//span[text()="删除数据"]')
        sched.click_attribute_button()
        sleep(2)
        sched.click_button('//div[@class="vxe-modal--box" and  .//div[text()="删除数据"]]//i[@class="ivu-icon ivu-icon-md-add"]')

        sched.click_button('//div[@class="flex-1 overflow-hidden"]//input[@class="ivu-select-input"]')
        sched.click_button('//div[@class="flex-1 overflow-hidden"]//li[2]')

        sched.click_button('//div[@class="vxe-modal--box" and  .//div[text()="删除数据"]]//input[@placeholder="请输入"]/preceding-sibling::i')
        sched.wait_for_loading_to_disappear()
        element = sched.get_find_element_xpath('//span[text()="添加覆盖日历。"]')
        ActionChains(driver).double_click(element).perform()
        sleep(1)
        sched.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[last()]')
        ele = sched.finds_elements(By.XPATH, '//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        if len(ele) == 1:
            sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(2)
        input_value = sched.get_find_element_xpath('//div[@class="flex-1 overflow-hidden"]//input[@placeholder="请输入"]').get_attribute("value")

        sched.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sched.click_save_button()
        ele = sched.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert 'AddOCalendar(Me.OperationMainRes,#2006/10/01 00:00:00#,#2006/10/15 00:00:00#,1)' in input_value
        assert len(ele) == 0
        assert not sched.has_fail_message()

    @allure.story("方案设置点击删除数据点击删除不报错")
    # @pytest.mark.run(order=1)
    def test_sched_delclick2(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.right_refresh_1('计划方案管理')
        ele = sched.get_find_element_xpath(
            '//span[text()="计划方案库"]/ancestor::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                '//span[text()="计划方案库"]/ancestor::span/preceding-sibling::span'
            )
        sleep(1)
        name = [
            "方案属性设置点击不报错",
        ]

        ele = sched.get_find_element_xpath(
            f'//span[text()="{name[0]}"]/ancestor::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                f'//span[text()="{name[0]}"]/ancestor::span/preceding-sibling::span'
            )
        sched.click_button(f'//span[span[text()="{name[0]}"]]/parent::li//ul//span[text()="删除数据"]')
        sched.click_attribute_button()
        sleep(2)
        sched.click_button('//div[@class="vxe-modal--box" and  .//div[text()="删除数据"]]//input[@placeholder="请输入"]')
        sleep(1)
        sched.click_button('//div[@class="vxe-modal--box" and  .//div[text()="删除数据"]]//i[@class="ivu-icon ivu-icon-md-close"]')
        sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(1)
        sched.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sched.click_save_button()
        ele = sched.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not sched.has_fail_message()

    @allure.story("方案设置点击执行存储过程点击不报错")
    # @pytest.mark.run(order=1)
    def test_sched_click3(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.right_refresh_1('计划方案管理')
        ele = sched.get_find_element_xpath(
            '//span[text()="计划方案库"]/ancestor::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                '//span[text()="计划方案库"]/ancestor::span/preceding-sibling::span'
            )
        sleep(1)
        name = [
            "方案属性设置点击不报错",
        ]
        ele = sched.finds_elements(By.XPATH, f'//label[text()="{name[0]}"]')
        if len(ele) == 0:
            sched.add_copy_sched(name)
        sched.click_button(f'//span[@class="ivu-tree-title"][span[text()="{name[0]}"]]')
        sched.click_button('//div[@class="command-select-list"]/div/span[text()="执行存储过程"]')
        sched.click_add_commandbutton()
        sleep(2)

        ele = sched.get_find_element_xpath(
            f'//span[text()="{name[0]}"]/ancestor::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                f'//span[text()="{name[0]}"]/ancestor::span/preceding-sibling::span'
            )
        sched.click_button(f'//span[span[text()="{name[0]}"]]/parent::li//ul//span[text()="执行存储过程"]')
        sched.click_attribute_button()
        for row in range(1, 4):
            input_xpath = f'(//table[@class="vxe-table--body"])[last()]//tr[{row}]/td[3]//input'
            sched.click_button(input_xpath)
            sched.enter_texts(input_xpath, str(row))

        rows_and_options = [
            (4, 1),  # 第4行选第1个选项
            (5, 2)  # 第5行选第2个选项
        ]

        for row_num, option_num in rows_and_options:
            # 点击下拉框
            dropdown_xpath = f'(//table[@class="vxe-table--body"])[last()]//tr[{row_num}]/td[3]//input'
            sched.click_button(dropdown_xpath)
            sleep(1)

            # 点击对应选项
            option_xpath = f'(//div[text()="制造订单"])[{option_num}]'
            sched.click_button(option_xpath)
            sleep(1)

        for i in range(7, 10):
            sched.click_button(f'//table[@class="vxe-table--body"]//tr[{i}]/td[3]//i')
            sched.wait_for_loading_to_disappear()
            sleep(1)
            element = sched.get_find_element_xpath('//span[text()="添加覆盖日历。"]')
            ActionChains(driver).double_click(element).perform()
            sleep(1)
            sched.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[last()]')
            ele = sched.finds_elements(By.XPATH, '//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
            sleep(1)
            if len(ele) == 1:
                sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sched.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sched.click_save_button()
        ele = sched.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not sched.has_fail_message()

    @allure.story("删除测试方案")
    # @pytest.mark.run(order=1)
    def test_sched_delsched3(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        names = ["排产方案(订单级)复制ABC", "排产方案(订单级)复制ABCD", "方案属性设置点击不报错", "shiftCommand", "ctrlCommand"]
        sched.del_all_sched(names)

        xpath = '(//div[contains(@class,"ivu-radio-group-button")])[1]/label'
        remaining = driver.find_elements(By.XPATH, xpath)

        assert not any(ele.text in names for ele in remaining), "测试方案未删除成功"
        assert not sched.has_fail_message()

    @allure.story("删除表达式方案")
    # @pytest.mark.run(order=1)
    def test_sched_delsched4(self, login_to_sched):
        driver = login_to_sched  # WebDriver 实例
        expression = ExpressionPage(driver)
        list_ = ["系统管理", "系统设置", "表达式管理"]
        for v in list_:
            expression.click_button(f'(//span[text()="{v}"])[1]')

        value = ['策略方案自定义11', '策略方案自定义123']
        expression.del_all(xpath='//div[div[p[text()="名称"]]]//input', value=value)
        ele = expression.get_find_element_xpath('//div[div[p[text()="名称"]]]//input')
        ele.send_keys(Keys.CONTROL, "a")
        ele.send_keys(Keys.DELETE)
        itemdata = [
            driver.find_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{v}"]]]/td[2]')
            for v in value[:2]
        ]
        assert all(len(elements) == 0 for elements in itemdata)
        assert not expression.has_fail_message()
