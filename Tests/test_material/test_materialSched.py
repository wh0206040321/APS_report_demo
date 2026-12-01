import logging
from time import sleep

import allure
import pytest
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from Pages.itemsPage.adds_page import AddsPages
from Pages.itemsPage.login_page import LoginPage
from Pages.itemsPage.sched_page import SchedPage
from Utils.data_driven import DateDriver
from Utils.driver_manager import create_driver, safe_quit, capture_screenshot


@pytest.fixture(scope="module")  # (scope="class")这个参数表示整个测试类共用同一个浏览器，默认一个用例执行一次
def login_to_materialSched():
    driver = None
    try:
        """初始化并返回 driver"""
        date_driver = DateDriver()
        # 初始化 driver
        driver = create_driver(date_driver.driver_path)
        driver.implicitly_wait(3)

        # 初始化登录页面
        page = LoginPage(driver)  # 初始化登录页面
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
        page.click_button('(//span[text()="物控方案管理"])[1]')  # 点击物控方案管理
        page.wait_for_el_loading_mask()
        yield driver  # 提供给测试用例使用
    finally:
        if driver:
            safe_quit(driver)


@allure.feature("物控方案管理表测试用例")
@pytest.mark.run(order=142)
class TestMaterialSchedPage:
    @allure.story("添加物控方案管理信息 不填写数据点击确认 不允许提交")
    # @pytest.mark.run(order=1)
    def test_materialsched_addfail1(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.click_add_schedbutton()  # 点击添加方案

        sched.click_name_ok()  # 点击确定
        message = sched.get_error_messagetext()
        sched.click_button('(//button[span[text()="取消"]])[2]')
        # 检查元素是否包含子节点
        assert message == "名称不能为空"
        assert not sched.has_fail_message()

    @allure.story("添加物控方案管理信息 只填写复制方案 不允许提交")
    # @pytest.mark.run(order=1)
    def test_materialsched_addfail2(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage

        sched.click_add_schedbutton()  # 点击添加方案
        sched.click_button('//div[label[text()="创建方式"]]//label[text()="复制方案"]')
        sched.click_button(
            '//label[text()="选择复制的方案"]/following-sibling::div/div'
        )  # 点击下拉框
        sched.click_button('//div[@class="ivu-select-dropdown ivu-select-dropdown-transfer"]/ul[2]/li[1]')

        sched.click_name_ok()  # 点击确定
        message = sched.get_error_messagetext()
        sched.click_button('(//button[span[text()="取消"]])[2]')
        # 检查元素是否包含子节点
        assert message == "名称不能为空"
        assert not sched.has_fail_message()

    @allure.story("添加物控方案管理信息 添加重复 不允许提交")
    # @pytest.mark.run(order=1)
    def test_materialsched_addrepeat(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.wait_for_el_loading_mask()
        ele = sched.get_find_element_xpath(
            '//div[@class="h-69 background-ffffff"]//label[1]'
        ).text

        sched.click_add_schedbutton()  # 点击添加方案
        sched.enter_texts(
            '//label[text()="名称"]/following-sibling::div//input', ele
        )

        sched.click_name_ok()  # 点击确定
        message = sched.get_error_message()
        sched.click_button('(//button[span[text()="取消"]])[2]')
        # 检查元素是否包含子节点
        assert message == "物控方案已存在"
        assert not sched.has_fail_message()

    @allure.story("添加复制方案成功")
    # @pytest.mark.run(order=1)
    def test_materialsched_addrepeatsuccess(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.wait_for_el_loading_mask()
        ele = sched.get_find_element_xpath(
            '//div[@class="h-69 background-ffffff"]//label[1]'
        ).text

        sched.click_add_schedbutton()  # 点击添加方案
        name = "22"
        sched.enter_texts(
            '//label[text()="名称"]/following-sibling::div//input', f"{name}"
        )
        sched.click_button('//div[label[text()="创建方式"]]//label[text()="复制方案"]')
        sched.click_button(
            '//label[text()="选择复制的方案"]/following-sibling::div/div'
        )  # 点击下拉框
        sched.click_button(f'//li[text()="{ele}"]')
        sched.click_name_ok()  # 点击确定
        sched.click_save_button()  # 点击保存
        sleep(1)

        element = driver.find_element(
            By.XPATH, f'//span[span[text()="{name}"]]/preceding-sibling::span'
        )
        driver.execute_script("arguments[0].scrollIntoView();", element)

        # 判断下拉框为打开还是关闭
        sleep(1)
        sel = sched.get_find_element_xpath(
            f'//span[span[text()="{name}"]]/preceding-sibling::span'
        )
        if "ivu-tree-arrow" in sel.get_attribute("class"):
            sched.click_button(f'//span[span[text()="{name}"]]/preceding-sibling::span')

        addtext = sched.get_find_element_xpath(
            f'(//div[@class="ivu-radio-group ivu-radio-group-small ivu-radio-small ivu-radio-group-button"])[1]/label[text()="{name}"]'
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

    @allure.story("删除刚才添加的方案")
    # @pytest.mark.run(order=1)
    def test_materialsched_delsched1(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        # 选中为22的方案
        name = '22'
        sched.click_button(
            f'(//div[@class="ivu-radio-group ivu-radio-group-small ivu-radio-small ivu-radio-group-button"])[1]/label[text()="{name}"]'
        )
        sched.click_del_schedbutton()  # 点击删除
        sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')

        # 点击保存
        sched.click_save_button()
        ele = sched.finds_elements(
            By.XPATH,
            f'(//div[@class="ivu-radio-group ivu-radio-group-small ivu-radio-small ivu-radio-group-button"])[1]/label[text()="{name}"]',
        )
        assert len(ele) == 0
        assert not sched.has_fail_message()

    @allure.story("添加方案成功")
    # @pytest.mark.run(order=1)
    def test_materialsched_addsuccess(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "33"
        sched.click_add_schedbutton()  # 点击添加方案
        sched.enter_texts('//label[text()="名称"]/following-sibling::div//input', name)
        sched.click_name_ok()  # 点击确定
        sched.click_save_button()  # 点击保存
        sleep(1)
        addtext = sched.get_find_element_xpath(
            f'(//div[@class="ivu-radio-group ivu-radio-group-small ivu-radio-small ivu-radio-group-button"])[1]/label[text()="{name}"]'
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

    @allure.story("没有选中行 添加命令 不允许添加")
    # @pytest.mark.run(order=1)
    def test_materialsched_addcommandfail(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.wait_for_el_loading_mask()

        # 选中命令点击添加
        sched.click_button(
            '//div[@class="command-select-list"]/div[1]'
        )
        ele = sched.get_find_element_xpath('//button[i[@class="ivu-icon ivu-icon-md-add"]]')
        sleep(1)
        assert not ele.is_enabled()
        assert not sched.has_fail_message()

    @allure.story("添加命令成功")
    # @pytest.mark.run(order=1)
    def test_materialsched_addcommandsuccess(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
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
            By.XPATH, '//span[span[text()="33"]]/preceding-sibling::span'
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
    def test_materialsched_delcommandsuccess(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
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
                By.XPATH, '//span[span[text()="33"]]/preceding-sibling::span'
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
    def test_materialsched_addcommandsuccess2(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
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
            By.XPATH, '//span[span[text()="33"]]/preceding-sibling::span'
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
    def test_materialsched_upcommand(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage

        sched.wait_for_el_loading_mask()
        command = sched.get_find_element_xpath(
            '//ul[@class="ivu-tree-children" and @visible="visible"]/li/ul[last()]/li/ul[2]//span[2]'
        ).text

        element = driver.find_element(
            By.XPATH, '//span[span[text()="33"]]/preceding-sibling::span'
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
    def test_materialsched_downcommand(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.wait_for_el_loading_mask()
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
    def test_materialsched_delsched2(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = '33'
        # 选中为33的方案
        sched.click_button(
            f'(//div[@class="ivu-radio-group ivu-radio-group-small ivu-radio-small ivu-radio-group-button"])[1]/label[text()="{name}"]'
        )
        sched.click_del_schedbutton()  # 点击删除
        sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')

        # 点击保存
        sched.click_save_button()
        ele = driver.find_elements(
            By.XPATH,
            f'(//div[@class="ivu-radio-group ivu-radio-group-small ivu-radio-small ivu-radio-group-button"])[1]/label[text()="{name}"]',
        )
        sched.right_refresh_1('物控方案管理')
        assert len(ele) == 0
        assert not sched.has_fail_message()

    @allure.story("shift多选命令成功")
    # @pytest.mark.run(order=1)
    def test_materialsched_addshiftCommand(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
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
        sched.right_refresh_1('物控方案管理')

        # 判断下拉框为打开还是关闭
        sleep(1)
        sel = sched.get_find_element_xpath(
            f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span'
        )
        if "ivu-tree-arrow-open" not in sel.get_attribute("class"):
            sched.click_button(f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span')

        addtext = sched.get_find_element_xpath(
            f'(//div[@class="ivu-radio-group ivu-radio-group-small ivu-radio-small ivu-radio-group-button"])[1]/label[text()="{name}"]'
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
    def test_materialsched_addctrlCommand(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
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
        sched.right_refresh_1('物控方案管理')

        # 判断下拉框为打开还是关闭
        sleep(1)
        sel = sched.get_find_element_xpath(
            f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span'
        )
        if "ivu-tree-arrow-open" not in sel.get_attribute("class"):
            sched.click_button(f'//span[text()="{name}"]/ancestor::span/preceding-sibling::span')

        addtext = sched.get_find_element_xpath(
            f'(//div[@class="ivu-radio-group ivu-radio-group-small ivu-radio-small ivu-radio-group-button"])[1]/label[text()="{name}"]'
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
    def test_materialsched_addrepeatsuccess1(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        ele = sched.get_find_element_xpath(
            '//div[@class="h-69 background-ffffff"]//label[1]'
        ).text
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
            By.XPATH, f'//span[span[text()="{name}"]]/preceding-sibling::span'
        )
        driver.execute_script("arguments[0].scrollIntoView();", element)

        # 判断下拉框为打开还是关闭
        sleep(1)
        sel = sched.get_find_element_xpath(
            f'//span[span[text()="{name}"]]/preceding-sibling::span'
        )
        if "ivu-tree-arrow" in sel.get_attribute("class"):
            sched.click_button(f'//span[span[text()="{name}"]]/preceding-sibling::span')

        addtext = sched.get_find_element_xpath(
            f'(//div[@class="ivu-radio-group ivu-radio-group-small ivu-radio-small ivu-radio-group-button"])[1]/label[text()="{name}"]'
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

    @allure.story("齐套供应设置-公共数据计划单元，物料需求计算公式，需求源选择及数据过滤，供应源选择及数据过滤选择成功")
    # @pytest.mark.run(order=1)
    def test_materialsched_attribute1(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.right_refresh_1('物控方案管理')
        adds = AddsPages(driver)
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        select_list = [
            {"select": '//div[div[text()="公共数据计划单元 "]]//input[@class="ivu-select-input"]', "value": '//div[div[text()="公共数据计划单元 "]]//ul[@class="ivu-select-dropdown-list"]/li[1]'},
            {"select": '//div[div[text()="物料需求计算公式 "]]//input[@class="ivu-select-input"]', "value": '//div[div[text()="物料需求计算公式 "]]//ul[@class="ivu-select-dropdown-list"]/li[1]'},
        ]
        adds.batch_modify_select_input(select_list)

        text_list = [
            '//div[div[text()="供应源选择及数据过滤 "]]/div[2]',
            '//div[div[text()="需求源选择及数据过滤 "]]/div[2]',
        ]
        sched.batch_sched_dialog_box(text_list)


        sleep(2)
        # 提取 select_list 中的 select 字段
        select_only = [item["select"] for item in select_list]
        before_all_value1 = adds.batch_acquisition_input(select_only)
        before_all_value2 = adds.batch_acquisition_text(text_list)
        all_value1 = [before_all_value1, before_all_value2]

        sched.click_button('//div[text()=" 齐套指标输出 "]')
        sched.click_button('//div[div[text()="用户自定义指标项输出 "]]/div[2]')
        ele = sched.get_find_element_xpath(
            '//label[span[text()=" 1.常规齐套率 "]]/span[1]'
        ).get_attribute('class')
        if 'is--checked' not in ele:
            sched.click_button('//label[span[text()=" 1.常规齐套率 "]]/span[1]')
        sched.click_button('(//button[@class="ivu-btn ivu-btn-primary"])[4]')
        sleep(1)
        before_value = sched.get_find_element_xpath('//div[div[text()="用户自定义指标项输出 "]]/div[2]').text

        sched.get_after_value(name)
        sleep(2)
        before_all_value1 = adds.batch_acquisition_input(select_only)
        before_all_value2 = adds.batch_acquisition_text(text_list)
        all_value2 = [before_all_value1, before_all_value2]

        sched.click_button('//div[text()=" 齐套指标输出 "]')
        after_value = sched.get_find_element_xpath('//div[div[text()="用户自定义指标项输出 "]]/div[2]').text
        sched.right_refresh('物控方案管理')
        assert all_value1 == all_value2 and after_value in before_value
        assert not sched.has_fail_message()

    @allure.story("齐套供应设置-预占料供应数据筛选，标准需求表数据筛选，标准供应表数据筛选，标准供应表排序条件式，供需分配有效条件式设置成功")
    # @pytest.mark.run(order=1)
    def test_materialsched_attribute2(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.right_refresh_1('物控方案管理')
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        value_list = ['预占料供应数据筛选', '标准需求表数据筛选', '标准供应表数据筛选', '标准供应表排序条件式', '供需分配有效条件式']
        sched.add_absolute_value(value_list)
        sleep(1)
        before_value = sched.get_element_text_list(value_list)
        sched.get_after_value(name)
        after_value = sched.get_element_text_list(value_list)
        sched.right_refresh('物控方案管理')
        assert after_value == before_value and all(before_value)
        assert not sched.has_fail_message()

    @allure.story("属性设置-标准需求表数据排序-降序")
    # @pytest.mark.run(order=1)
    def test_materialsched_requirements_sorting1(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        sleep(2)
        # 点击对话框
        sched.click_button(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sleep(2)
        sched.click_button(
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-add"]')
        sleep(2)

        ele = driver.find_elements(
            By.XPATH,
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"]',
        )
        ele[0].click()
        sched.click_button('//div[text()="BOM版本"]')
        sele_text1 = ele[0].get_attribute("value")
        ele[1].click()
        sched.click_button('//div[text()="降序"]')
        sele_text2 = ele[1].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        sched.right_refresh('物控方案管理')
        assert (
                before_input == after_input and 'BOM版本 desc' in before_input
                and sele_text1 == "BOM版本"
                and sele_text2 == "降序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-标准需求表数据排序-升序")
    # @pytest.mark.run(order=1)
    def test_materialsched_requirements_sorting2(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        sleep(2)
        # 点击对话框
        sched.click_button(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sleep(2)
        ele = driver.find_elements(
            By.XPATH,
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"]',
        )
        ele[0].click()
        sched.click_button('//div[text()="BOM版本"]')
        sele_text1 = ele[0].get_attribute("value")
        ele[1].click()
        sched.click_button('//div[text()="升序"]')
        sele_text2 = ele[1].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        sched.right_refresh('物控方案管理')
        assert (
                before_input == after_input and 'BOM版本 asc' in before_input
                and sele_text1 == "BOM版本"
                and sele_text2 == "升序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-标准需求表数据排序-添加标准需求表数据排序表达式")
    # @pytest.mark.run(order=1)
    def test_materialsched_requirements_sorting3(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        sleep(2)
        # 点击对话框
        sched.click_button(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sched.click_button('//button[@title="添加"]')
        sched.wait_for_loading_to_disappear()
        sched.click_button('(//div[text()=" 高级 "])[1]')
        # 首先，定位到你想要双击的元素
        element_to_double_click = driver.find_element(
            By.XPATH, '//span[text()="取得绝对值"]'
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
        sched.click_button(
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-add"]')

        ele = driver.find_elements(
            By.XPATH,
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"]',
        )
        ele[2].click()
        sched.click_button('(//div[text()="策略方案自定义123"])[last()]')
        sele_text1 = ele[2].get_attribute("value")
        ele[3].click()
        sched.click_button('(//div[text()="升序"])[last()]')
        sele_text2 = ele[3].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        sched.right_refresh('物控方案管理')
        assert (
                before_input == after_input and '策略方案自定义123 asc' in before_input
                and sele_text1 == "策略方案自定义123"
                and sele_text2 == "升序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-标准需求表数据排序-修改标准需求表数据排序表达式")
    # @pytest.mark.run(order=1)
    def test_materialsched_requirements_sorting4(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sched.click_button(
            '(//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"])[3]')
        sleep(0.5)
        sched.click_button(
            '(//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"])[3]')
        sched.click_button('//button[@title="编辑"]')
        sched.wait_for_loading_to_disappear()
        sched.click_button('(//div[text()=" 高级 "])[1]')
        # 首先，定位到你想要双击的元素
        element_to_double_click = driver.find_element(
            By.XPATH, '//span[text()="取得绝对值"]'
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
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"]',
        )
        sele_text1 = ele[2].get_attribute("value")
        sele_text2 = ele[3].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        assert (
                before_input and '策略方案自定义123 asc' in before_input
                and sele_text1 == "策略方案自定义123"
                and sele_text2 == "升序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-标准需求表数据排序-往上移动表达式")
    # @pytest.mark.run(order=1)
    def test_materialsched_requirements_sorting5(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 点击对话框
        sched.click_button(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sched.click_button(
            '(//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"])[3]')
        sleep(0.5)
        sched.click_button(
            '(//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"])[3]')
        sched.click_button(
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-arrow-up"]')

        ele = driver.find_elements(
            By.XPATH,
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"]',
        )
        sele_text1 = ele[0].get_attribute("value")
        sele_text2 = ele[1].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        sched.right_refresh('物控方案管理')
        assert (
                before_input == after_input and '策略方案自定义123 asc,BOM版本 asc' in before_input
                and sele_text1 == "策略方案自定义123"
                and sele_text2 == "升序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-标准需求表数据排序-往下移动表达式")
    # @pytest.mark.run(order=1)
    def test_materialsched_requirements_sorting6(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 选择排产方案(订单级)复制方案
        sched.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        sched.click_attribute_button()
        # 点击对话框
        sched.click_button(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sched.click_button(
            '(//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"])[1]')
        sleep(0.5)
        sched.click_button(
            '(//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"])[1]')
        sched.click_button(
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-arrow-down"]')

        ele = driver.find_elements(
            By.XPATH,
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"]',
        )
        sele_text1 = ele[2].get_attribute("value")
        sele_text2 = ele[3].get_attribute("value")
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        assert (
                before_input and 'BOM版本 asc,策略方案自定义123 asc' in before_input
                and sele_text1 == "策略方案自定义123"
                and sele_text2 == "升序"
        )
        assert not sched.has_fail_message()

    @allure.story("属性设置-标准需求表数据排序-删除表达式成功")
    # @pytest.mark.run(order=1)
    def test_materialsched_requirements_sorting7(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = "排产方案(订单级)复制"
        # 点击对话框
        sched.click_button(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        sched.click_button(
            '(//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"])[1]')
        sleep(0.5)
        sched.click_button(
            '(//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"])[1]')
        sched.click_button(
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-close"]')
        sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(1)
        sched.click_button(
            '(//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"])[1]')
        sleep(0.5)
        sched.click_button(
            '(//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//input[@class="vxe-input--inner"])[1]')
        sched.click_button(
            '//div[text()="排序规则"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-close"]')
        sched.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        sleep(1)
        sched.click_ok_button()
        sleep(2)
        # 获取输入框数据
        before_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        sched.get_after_value(name)
        after_input = sched.get_find_element_xpath(
            '//div[text()="标准需求表数据排序 "]/following-sibling::div//p'
        ).text
        sched.right_refresh('物控方案管理')
        assert (
                '策略方案自定义123 asc' not in before_input and 'BOM版本 asc' not in before_input
                and before_input == after_input
        )
        assert not sched.has_fail_message()

    @allure.story("方案设置点击存储过程执行点击不报错")
    # @pytest.mark.run(order=1)
    def test_materialsched_click1(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        sched.right_refresh_1('物控方案管理')
        ele = sched.get_find_element_xpath(
            '//span[text()="物控方案库"]/parent::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                '//span[text()="物控方案库"]/parent::span/preceding-sibling::span'
            )
        sleep(1)
        name = [
            "方案属性设置点击不报错",
        ]
        ele = sched.finds_elements(By.XPATH, f'//label[text()="{name[0]}"]')
        if len(ele) == 0:
            sched.add_copy_sched(name)
        element = sched.get_find_element_xpath(
            f'//span[text()="{name[0]}"]/parent::span/preceding-sibling::span'
        )
        driver.execute_script("arguments[0].scrollIntoView();", element)
        sched.click_button(f'//span[@class="ivu-tree-title"]/span[text()="{name[0]}"]')
        sched.click_button('//div[@class="command-select-list"]/div/span[text()="执行存储过程"]')
        sched.click_add_commandbutton()

        ele = sched.get_find_element_xpath(
            f'//span[text()="{name[0]}"]/parent::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                f'//span[text()="{name[0]}"]/parent::span/preceding-sibling::span'
            )
        sched.click_button(f'//span[text()="{name[0]}"]/parent::span/parent::li//ul//span[text()="执行存储过程"]')
        sched.click_attribute_button()
        fields = {
            '存储过程名称': '存储过程',
            '存储过程参数值(;)': '存储过程',
            '备注': '存储过程',
        }
        # 遍历并操作每个字段
        for label_text, input_value in fields.items():
            # 输入框XPath
            input_xpath = f'//div[div[text()="{label_text} "]]/div[2]//input'

            # 点击并输入
            sched.click_button(input_xpath)
            sched.enter_texts(input_xpath, input_value)

        # 特殊处理：下拉选择
        sched.click_button('//div[div[text()="存储过程返回值 "]]/div[2]//input[@class="ivu-select-input"]')
        sched.click_button('//li[text()="一个返回值"]')
        sched.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[last()]')
        sched.click_save_button()
        ele = sched.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not sched.has_fail_message()

    @allure.story("方案设置点击运行接口点击不报错")
    # @pytest.mark.run(order=1)
    def test_materialsched_click2(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        ele = sched.get_find_element_xpath(
            '//span[text()="物控方案库"]/parent::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                '//span[text()="物控方案库"]/parent::span/preceding-sibling::span'
            )
        sleep(1)
        name = [
            "方案属性设置点击不报错",
        ]
        ele = sched.finds_elements(By.XPATH, f'//label[text()="{name[0]}"]')
        if len(ele) == 0:
            sched.add_copy_sched(name)
        element = sched.get_find_element_xpath(
            f'//span[text()="{name[0]}"]/parent::span/preceding-sibling::span'
        )
        driver.execute_script("arguments[0].scrollIntoView();", element)
        sched.click_button(f'//span[@class="ivu-tree-title"]/span[text()="{name[0]}"]')
        sched.click_button('//div[@class="command-select-list"]/div/span[text()="运行接口"]')
        sched.click_add_commandbutton()

        ele = sched.get_find_element_xpath(
            f'//span[text()="{name[0]}"]/parent::span/preceding-sibling::span'
        ).get_attribute('class')
        if 'ivu-tree-arrow-open' not in ele:
            sched.click_button(
                f'//span[text()="{name[0]}"]/parent::span/preceding-sibling::span'
            )
        sched.click_button(f'//span[text()="{name[0]}"]/parent::span/parent::li//ul//span[text()="运行接口"]')
        sched.click_attribute_button()
        dropdown_fields = ['接口名称', '用户', '排产单元']

        for field in dropdown_fields:
            sleep(1)
            # 点击下拉框
            sched.click_button(f'//div[div[text()="{field} "]]/div[2]//input[@class="ivu-select-input"]')
            # 选择第2个选项
            sched.click_button(f'//div[div[text()="{field} "]]/div[2]/div/div[2]//li[2]')
            sched.click_button('//div[div[text()="用户 "]]/div[1]')

        # 备注字段
        sched.click_button('//div[div[text()="备注 "]]/div[2]//input')
        sched.enter_texts('//div[div[text()="备注 "]]/div[2]//input', '测试')
        sched.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[last()]')
        sched.click_save_button()
        ele = sched.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not sched.has_fail_message()

    @allure.story("删除测试方案")
    # @pytest.mark.run(order=1)
    def test_materialsched_delsched3(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        names = ["排产方案(订单级)复制", "方案属性设置点击不报错", "shiftCommand", "ctrlCommand"]
        sched.del_all_sched(names)

        xpath = '(//div[contains(@class,"ivu-radio-group-button")])[1]/label'
        remaining = driver.find_elements(By.XPATH, xpath)

        assert not any(ele.text in names for ele in remaining), "测试方案未删除成功"
        assert not sched.has_fail_message()

    @allure.story("添加复制测试方案，配置同步使用")
    # @pytest.mark.run(order=1)
    def test_materialsched_addrepeatsuccess2(self, login_to_materialSched):
        driver = login_to_materialSched  # WebDriver 实例
        sched = SchedPage(driver)  # 用 driver 初始化 SchedPage
        name = [
            "物控方案(订单级)同步1",
            "物控方案(订单级)同步2",
            "物控方案(订单级)同步3",
        ]
        sched.add_copy_materialsched(name)
        eles = sched.finds_elements(By.XPATH, '//span[@class="ivu-tree-title"]')
        all_texts = [ele.text for ele in eles]
        assert all(n in all_texts for n in name), f"不是所有名称都存在。现有的元素: {all_texts}"
        assert not sched.has_fail_message()
