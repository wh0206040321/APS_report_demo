import logging
import random
import re
from datetime import date
from time import sleep

import allure
import pytest
from selenium.common.exceptions import WebDriverException, TimeoutException
from selenium.common import StaleElementReferenceException
from selenium.webdriver import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from Pages.itemsPage.adds_page import AddsPages
from Pages.itemsPage.spec1_page import Spec1Page
from Pages.itemsPage.login_page import LoginPage
from Utils.data_driven import DateDriver
from Utils.driver_manager import create_driver, safe_quit, capture_screenshot


@pytest.fixture(scope="module")  # (scope="class")这个参数表示整个测试类共用同一个浏览器，默认一个用例执行一次
def login_to_spec1():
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
        page.click_button('(//span[text()="计划管理"])[1]')  # 点击计划管理
        page.click_button('(//span[text()="计划生产特征"])[1]')  # 点击计划生产特征
        page.click_button('(//span[text()="生产特征1"])[1]')  # 点击生产特征1
        page.wait_for_loading_to_disappear()
        yield driver  # 提供给测试用例使用
    finally:
        if driver:
            safe_quit(driver)


@allure.feature("生产特征表测试用例")
@pytest.mark.run(order=2)
class TestSpecPage:
    @allure.story("添加生产特征信息 不填写数据点击确认 不允许提交，添加新布局")
    # @pytest.mark.run(order=1)
    def test_spec_addfail(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        layout = "测试布局A"
        spec.add_layout(layout)
        name = spec.get_find_element_xpath(
            f'//div[@class="tabsDivItemCon"]/div[text()=" {layout} "]'
        ).text
        spec.click_add_button()
        # 代码xpath
        input_box = spec.get_find_element_xpath(
            '(//label[text()="代码"])[1]/parent::div//input'
        )
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        # 断言边框颜色是否为红色（可以根据实际RGB值调整）
        sleep(1)
        border_color = input_box.value_of_css_property("border-color")
        expected_color = "rgb(237, 64, 20)"  # 红色的 rgb 值
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        spec.right_refresh('生产特征1')
        assert (
            border_color == expected_color
        ), f"预期边框颜色为{expected_color}, 但得到{border_color}"
        assert layout == name
        assert not spec.has_fail_message()

    @allure.story("数字文本框 只允许填写数字")
    # @pytest.mark.run(order=1)
    def test_spec_addnum(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        spec.click_add_button()  # 检查点击添加
        ele = spec.get_find_element_xpath(
            '(//label[text()="显示顺序"])[1]/parent::div//input'
        )
        ele.send_keys(Keys.CONTROL, "a")
        ele.send_keys(Keys.DELETE)
        # 数值特征数字框输入文字字母符号数字
        spec.enter_texts(
            '(//label[text()="显示顺序"])[1]/parent::div//input', "e1文字abc。.？~1_2+=3"
        )
        sleep(1)
        # 获取显示顺序数字框
        specnum = spec.get_find_element_xpath(
            '(//label[text()="显示顺序"])[1]/parent::div//input'
        ).get_attribute("value")
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        spec.right_refresh('生产特征1')
        assert specnum == "1123", f"预期{specnum}"
        assert not spec.has_fail_message()

    @allure.story("下拉框选择成功")
    # @pytest.mark.run(order=1)
    def test_spec_addsel(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        spec.click_add_button()  # 检查点击添加
        # 显示颜色下拉框
        spec.click_button('(//label[text()="显示颜色"])[1]/parent::div//i')
        # 显示颜色
        spec.click_button('//span[text()="RGB(100,255,178)"]')
        # 获取下拉框数据
        specsel = spec.get_find_element_xpath(
            '//div[label[text()="显示颜色"]]/div//span[@class="ivu-select-selected-value"]'
        ).text
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        spec.right_refresh('生产特征1')
        assert specsel == "2", f"预期{specsel}"
        assert not spec.has_fail_message()

    @allure.story("校验数字文本框和文本框成功")
    # @pytest.mark.run(order=1)
    def test_spec_textverify(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = "1111111111111111333311222211112222211111111133331111111444441111111111111111111111111111111111111111"
        spec.click_add_button()  # 检查点击添加
        # 输入代码
        spec.enter_texts('(//label[text()="代码"])[1]/parent::div//input', name)
        spec.enter_texts('(//label[text()="名称"])[1]/parent::div//input', name)
        spec.enter_texts('(//label[text()="显示顺序"])[1]/parent::div//input', name)
        # 点击确定
        spec.click_button(
            '//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        spec.wait_for_loading_to_disappear()
        adddata = spec.get_find_element_xpath(
            f'//tr[./td[2][.//span[text()="{name}"]]]/td[2]'
        ).get_attribute('innerText')
        num_ = spec.get_find_element_xpath(
            f'//tr[./td[2][.//span[text()="{name}"]]]/td[5]'
        ).get_attribute("innerText")
        spec.right_refresh('生产特征1')
        assert adddata == name and num_ == '9999999999',f"预期数据是{name}，实际得到{adddata}"
        assert not spec.has_fail_message()

    @allure.story("添加数据成功")
    # @pytest.mark.run(order=1)
    def test_spec_addsuccess(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = "111"
        spec.add_spec_data(name)
        adddata = spec.get_find_element_xpath(
            f'//tr[./td[2][.//span[text()="{name}"]]]/td[2]'
        ).get_attribute("innerText")
        assert adddata == name, f"预期数据是111，实际得到{adddata}"
        assert not spec.has_fail_message()

    @allure.story("添加数据重复")
    # @pytest.mark.run(order=1)
    def test_spec_addrepeat(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = "111"
        spec.click_add_button()  # 检查点击添加
        # 输入代码
        spec.enter_texts('(//label[text()="代码"])[1]/parent::div//input', name)
        spec.enter_texts('(//label[text()="名称"])[1]/parent::div//input', name)
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        # 获取重复弹窗文字
        error_popup = spec.get_find_element_xpath(
            '//div[text()=" 记录已存在,请检查！ "]'
        ).get_attribute("innerText")
        spec.click_button('//div[@class="ivu-modal-footer"]//span[text()="关闭"]')
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert (
            error_popup == "记录已存在,请检查！"
        ), f"预期数据是记录已存在,请检查，实际得到{error_popup}"
        assert not spec.has_fail_message()

    @allure.story("取消删除数据")
    # @pytest.mark.run(order=1)
    def test_spec_delcancel(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = "111"
        # 定位内容为‘111’的行
        spec.click_button(f'//tr[./td[2][.//span[text()="{name}"]]]/td[2]')
        spec.click_del_button()  # 点击删除
        # 点击取消
        spec.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="取消"]')
        # 定位内容为‘111’的行
        itemdata = spec.get_find_element_xpath(
            f'//tr[./td[2][.//span[text()="{name}"]]]/td[2]'
        ).get_attribute('innerText')
        assert itemdata == name, f"预期{itemdata}"
        assert not spec.has_fail_message()

    @allure.story("添加测试数据")
    # @pytest.mark.run(order=1)
    def test_spec_addsuccess1(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = "1测试A"
        spec.click_add_button()  # 检查点击添加
        # 输入代码
        spec.enter_texts('(//label[text()="代码"])[1]/parent::div//input', name)
        spec.enter_texts('(//label[text()="名称"])[1]/parent::div//input', name)
        # 显示颜色下拉框
        spec.click_button('(//label[text()="显示颜色"])[1]/parent::div//i')
        # 显示颜色
        spec.click_button('//span[text()="RGB(100,255,178)"]')
        ele = spec.get_find_element_xpath(
            '(//label[text()="显示顺序"])[1]/parent::div//input'
        )
        ele.send_keys(Keys.CONTROL, "a")
        ele.send_keys(Keys.DELETE)
        # 显示顺序框输入文字字母符号数字
        spec.enter_texts(
            '(//label[text()="显示顺序"])[1]/parent::div//input', "20"
        )
        # 点击确定
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        spec.wait_for_loading_to_disappear()
        adddata = spec.get_find_element_xpath(
            f'//tr[./td[2][.//span[text()="{name}"]]]/td[2]'
        ).get_attribute("innerText")
        assert adddata == name, f"预期数据是1测试A，实际得到{adddata}"
        assert not spec.has_fail_message()

    @allure.story("修改代码重复")
    # @pytest.mark.run(order=1)
    def test_spec_editrepeat(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page

        # 选中1测试A物料代码
        spec.click_button('//tr[./td[2][.//span[text()="1测试A"]]]/td[2]')
        # 点击修改按钮
        spec.click_edi_button()
        # 物料代码输入111
        spec.enter_texts('(//label[text()="代码"])[1]/parent::div//input', "111")
        # 点击确定
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sleep(1)
        # 获取重复弹窗文字
        error_popup = spec.get_find_element_xpath(
            '//div[text()=" 记录已存在,请检查！ "]'
        ).get_attribute("innerText")
        spec.click_button('//div[@class="ivu-modal-footer"]//span[text()="关闭"]')
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert error_popup == "记录已存在,请检查！", f"预期数据{error_popup}"
        assert not spec.has_fail_message()

    @allure.story("修改代码成功")
    # @pytest.mark.run(order=1)
    def test_spec_editcodesuccess(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = "1测试A"
        # 选中1测试A代码
        spec.click_button(f'//tr[./td[2][.//span[text()="{name}"]]]/td[2]')
        # 点击修改按钮
        spec.click_edi_button()
        sleep(1)
        # 生成随机数
        random_int = random.randint(1, 10)
        text = name + f"{random_int}"
        # 物料代码输入
        spec.enter_texts(
            '(//label[text()="代码"])[1]/parent::div//input', f"{text}"
        )
        # 点击确定
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        spec.wait_for_loading_to_disappear()
        # 定位表格内容
        specdata = spec.get_find_element_xpath(
            f'//tr[./td[2][.//span[contains(text(),"{name}")]]]/td[2]'
        ).get_attribute("innerText")
        assert specdata == text, f"预期{specdata}"
        assert not spec.has_fail_message()

    @allure.story("把修改后的代码改回来")
    # @pytest.mark.run(order=1)
    def test_spec_editcodesuccess2(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = "1测试A"
        # 选中1测试A代码
        spec.click_button(f'//tr[./td[2][.//span[contains(text(),"{name}")]]]/td[2]')
        # 点击修改按钮
        spec.click_edi_button()
        # 代码输入
        spec.enter_texts('(//label[text()="代码"])[1]/parent::div//input', name)
        # 点击确定
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        spec.wait_for_loading_to_disappear()
        # 定位表格内容
        specdata = spec.get_find_element_xpath(
            f'//tr[./td[2][.//span[text()="{name}"]]]/td[2]'
        ).get_attribute("innerText")
        assert specdata == name, f"预期{specdata}"
        assert not spec.has_fail_message()

    @allure.story("修改名称，显示颜色成功")
    # @pytest.mark.run(order=1)
    def test_spec_editnamesuccess(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = "1测试A"
        # 选中代码
        spec.click_button(f'//tr[./td[2][.//span[text()="{name}"]]]/td[2]')
        # 点击修改按钮
        spec.click_edi_button()
        sleep(1)
        # 生成随机数
        random_int = random.randint(1, 10)
        text = name + f"{random_int}"
        # 输入修改的物料名称
        spec.enter_texts(
            '(//label[text()="名称"])[1]/parent::div//input', f"{text}"
        )
        # 获取修改好的值
        editname = spec.get_find_element_xpath(
            '(//label[text()="名称"])[1]/parent::div//input'
        ).get_attribute("value")

        # 修改显示颜色下拉框
        spec.click_button('(//label[text()="显示颜色"])[1]/parent::div//i')
        sleep(0.5)
        spec.click_button('(//label[text()="显示颜色"])[1]/parent::div//i')
        # 显示颜色
        spec.click_button('//span[text()="RGB(242,128,255)"]')
        # 获取下拉框数据
        specsel = spec.get_find_element_xpath(
            '//div[label[text()="显示颜色"]]/div//span[@class="ivu-select-selected-value"]'
        ).text
        # 点击确定
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        spec.wait_for_loading_to_disappear()
        # 定位表格内容
        itemname = spec.get_find_element_xpath(
            f'//tr[./td[2][.//span[text()="{name}"]]]/td[3]/div'
        ).get_attribute("innerText")
        color = spec.get_find_element_xpath(
            f'//tr[./td[2][.//span[text()="{name}"]]]/td[4]/div'
        ).get_attribute("innerText")
        sleep(1)
        assert (
            itemname == editname
            and specsel == color
        )
        assert not spec.has_fail_message()

    @allure.story("刷新成功")
    # @pytest.mark.run(order=1)
    def test_spec_refreshsuccess(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page

        # 代码筛选框输入123
        spec.enter_texts(
            '//p[text()="代码"]/ancestor::div[2]//input', "123"
        )
        spec.click_ref_button()
        spectext = spec.get_find_element_xpath(
            '//p[text()="代码"]/ancestor::div[2]//input'
        ).get_attribute("innerText")
        assert spectext == "", f"预期{spectext}"
        assert not spec.has_fail_message()

    @allure.story("查询代码成功")
    # @pytest.mark.run(order=1)
    def test_spec_selectcodesuccess(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = "111"
        # 点击查询
        spec.click_sel_button()
        sleep(1)
        # 定位名称输入框
        element_to_double_click = driver.find_element(
            By.XPATH,
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[4]',
        )
        # 创建一个 ActionChains 对象
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element_to_double_click).perform()
        sleep(1)
        # 点击物料代码
        spec.click_button('//div[text()="代码" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击比较关系框
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[5]//input'
        )
        sleep(1)
        # 点击=
        spec.click_button('//div[text()="=" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击输入数值
        spec.enter_texts(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[6]//input',
            name,
        )
        sleep(1)

        # 点击确认
        spec.click_select_button()
        sleep(1)
        # 定位第一行是否为111
        speccode = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"])[2]//tr[1]/td[2]'
        ).text
        # 定位第二行没有数据
        speccode2 = driver.find_elements(
            By.XPATH,
            '(//table[contains(@class, "vxe-table--body")])[2]//tr[2]/td[2]',
        )
        spec.right_refresh('生产特征1')
        assert speccode == name and len(speccode2) == 0
        assert not spec.has_fail_message()

    @allure.story("没有数据时显示正常")
    # @pytest.mark.run(order=1)
    def test_spec_selectnodatasuccess(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page

        # 点击查询
        spec.click_sel_button()
        sleep(1)
        # 定位名称输入框
        element_to_double_click = driver.find_element(
            By.XPATH,
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[4]',
        )
        # 创建一个 ActionChains 对象
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element_to_double_click).perform()
        sleep(1)
        # 点击代码
        spec.click_button('//div[text()="代码" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击比较关系框
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[5]//input'
        )
        sleep(1)
        # 点击=
        spec.click_button('//div[text()="=" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击输入数值
        spec.enter_texts(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[6]//input',
            "没有数据",
        )
        sleep(1)

        # 点击确认
        spec.click_select_button()
        itemcode = driver.find_elements(
            By.XPATH,
            '(//table[@class="vxe-table--body"])[2]//tr[1]/td[2]',
        )
        spec.right_refresh('生产特征1')
        assert len(itemcode) == 0
        assert not spec.has_fail_message()

    @allure.story("查询显示顺序>10")
    # @pytest.mark.run(order=1)
    def test_spec_selectsuccess1(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page

        # 点击查询
        spec.click_sel_button()
        sleep(1)
        # 定位名称输入框
        element_to_double_click = driver.find_element(
            By.XPATH,
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[4]',
        )
        # 创建一个 ActionChains 对象
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element_to_double_click).perform()
        sleep(1)
        # 点击显示顺序
        spec.click_button('//div[text()="显示顺序" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击比较关系框
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[5]//input'
        )
        sleep(1)
        # 点击=
        spec.click_button('//div[text()=">" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击输入数值
        spec.enter_texts(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[6]//input',
            "10",
        )
        sleep(1)

        # 点击确认
        spec.click_select_button()
        # 定位第一行显示顺序
        speccode = spec.loop_judgment('(//table[@class="vxe-table--body"])[2]//tr/td[5]')
        spec.right_refresh('生产特征1')
        assert len(speccode) > 0
        assert all(int(code) > 10 for code in speccode)
        assert not spec.has_fail_message()

    @allure.story("查询名称包含1并且显示顺序>10")
    # @pytest.mark.run(order=1)
    def test_spec_selectsuccess2(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page

        # 点击查询
        spec.click_sel_button()
        sleep(1)

        # 定位名称输入框
        element_to_double_click = driver.find_element(
            By.XPATH,
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[4]',
        )
        # 创建一个 ActionChains 对象
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element_to_double_click).perform()
        sleep(1)
        # 点击物料名称
        spec.click_button('//div[text()="名称" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击（
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[3]'
        )
        spec.click_button('//div[text()="(" and contains(@optid,"opt_")]')
        # 点击比较关系框
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[5]//input'
        )
        sleep(1)
        # 点击包含
        spec.click_button('//div[text()="包含" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击输入数值
        spec.enter_texts(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[6]//input',
            "1",
        )

        # 点击（
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[7]'
        )
        spec.click_button('//div[text()=")" and contains(@optid,"opt_")]')

        double_click = driver.find_element(
            By.XPATH,
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[2]',
        )
        # 双击命令
        actions.double_click(double_click).perform()
        # 定义and元素的XPath
        and_xpath = '//div[text()="and" and contains(@optid,"opt_")]'

        try:
            # 首先尝试直接查找并点击and元素
            and_element = WebDriverWait(driver, 2).until(
                EC.presence_of_element_located((By.XPATH, and_xpath))
            )
            and_element.click()
        except:
            # 如果直接查找失败，进入循环双击操作
            max_attempts = 5
            attempt = 0
            and_found = False

            while attempt < max_attempts and not and_found:
                try:
                    # 执行双击操作
                    actions.double_click(double_click).perform()
                    sleep(1)

                    # 再次尝试查找and元素
                    and_element = WebDriverWait(driver, 2).until(
                        EC.presence_of_element_located((By.XPATH, and_xpath))
                    )
                    and_element.click()
                    and_found = True
                except:
                    attempt += 1
                    sleep(1)

            if not and_found:
                raise Exception(f"在{max_attempts}次尝试后仍未找到并点击到'and'元素")

        # 点击（
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[3]'
        )
        spec.click_button('//div[text()="(" and contains(@optid,"opt_")]')
        # 点击显示顺序
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[4]'
        )
        spec.click_button('//div[text()="显示顺序" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击比较关系框
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[5]//input'
        )
        # 点击>
        spec.click_button('//div[text()=">" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击输入数值
        spec.enter_texts(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[6]//input',
            "10",
        )
        # 点击（
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[7]'
        )
        spec.click_button('//div[text()=")" and contains(@optid,"opt_")]')

        sleep(1)

        # 点击确认
        spec.click_select_button()
        specname = spec.loop_judgment('(//table[@class="vxe-table--body"])[2]//tr/td[3]')
        speccode = spec.loop_judgment('(//table[@class="vxe-table--body"])[2]//tr/td[5]')
        spec.right_refresh('生产特征1')
        assert len(specname) > 0 and len(speccode) > 0
        assert all(int(code) > 10 for code in speccode) and all(
            "1" in name for name in specname
        )
        assert not spec.has_fail_message()

    @allure.story("以普开头或显示顺序>10")
    # @pytest.mark.run(order=1)
    def test_spec_selectsuccess3(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page

        # 点击查询
        spec.click_sel_button()
        sleep(1)

        # 定位名称输入框
        element_to_double_click = driver.find_element(
            By.XPATH,
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[4]',
        )
        # 创建一个 ActionChains 对象
        actions = ActionChains(driver)
        # 双击命令
        actions.double_click(element_to_double_click).perform()
        sleep(1)
        # 点击名称
        spec.click_button('//div[text()="名称" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击（
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[3]'
        )
        spec.click_button('//div[text()="(" and contains(@optid,"opt_")]')
        # 点击比较关系框
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[5]//input'
        )
        sleep(1)
        # 点击包含
        spec.click_button('//div[text()="Begins with" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击输入数值
        spec.enter_texts(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[6]//input',
            "普",
        )

        # 点击（
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[7]'
        )
        spec.click_button('//div[text()=")" and contains(@optid,"opt_")]')

        sleep(1)
        double_click = driver.find_element(
            By.XPATH,
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[2]',
        )
        # 双击命令
        sleep(1)
        actions.double_click(double_click).perform()
        # 定义or元素的XPath
        or_xpath = '//div[text()="or" and contains(@optid,"opt_")]'

        try:
            # 首先尝试直接查找并点击or元素
            and_element = WebDriverWait(driver, 2).until(
                EC.presence_of_element_located((By.XPATH, or_xpath))
            )
            and_element.click()
        except:
            # 如果直接查找失败，进入循环双击操作
            max_attempts = 5
            attempt = 0
            or_found = False

            while attempt < max_attempts and not or_found:
                try:
                    # 执行双击操作
                    actions.double_click(double_click).perform()
                    sleep(1)

                    # 再次尝试查找or元素
                    or_element = WebDriverWait(driver, 2).until(
                        EC.presence_of_element_located((By.XPATH, or_xpath))
                    )
                    or_element.click()
                    or_found = True
                except:
                    attempt += 1
                    sleep(1)

            if not or_found:
                raise Exception(f"在{max_attempts}次尝试后仍未找到并点击到'or'元素")

        # 点击（
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[3]'
        )
        spec.click_button('//div[text()="(" and contains(@optid,"opt_")]')
        # 点击显示顺序
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[4]'
        )
        spec.click_button('//div[text()="显示顺序" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击比较关系框
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[5]//input'
        )
        # 点击>
        spec.click_button('//div[text()=">" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击输入数值10
        spec.enter_texts(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[6]//input',
            "10",
        )
        # 点击（
        spec.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[2]/td[7]'
        )
        spec.click_button('//div[text()=")" and contains(@optid,"opt_")]')

        sleep(1)

        # 点击确认
        spec.click_select_button()
        # 获取目标表格第2个 vxe 表格中的所有数据行
        xpath_rows = '(//table[contains(@class, "vxe-table--body")])[2]//tr[contains(@class,"vxe-body--row")]'

        # 先拿到总行数
        base_rows = driver.find_elements(By.XPATH, xpath_rows)
        total = len(base_rows)

        valid_count = 0
        for idx in range(total):
            try:
                # 每次都按索引重新定位这一行
                row = driver.find_elements(By.XPATH, xpath_rows)[idx]
                tds = row.find_elements(By.TAG_NAME, "td")
                td3 = tds[2].text.strip()
                td5_raw = tds[4].text.strip()
                td5_val = int(td5_raw) if td5_raw else 0

                assert "普" in td3 or td5_val > 10, f"第 {idx + 1} 行不符合：td3={td3}, td5={td5_raw}"
                valid_count += 1

            except StaleElementReferenceException:
                # 如果行元素失效，再重试一次
                row = driver.find_elements(By.XPATH, xpath_rows)[idx]
                tds = row.find_elements(By.TAG_NAME, "td")
                td3 = tds[2].text.strip()
                td5_raw = tds[4].text.strip()
                td5_val = int(td5_raw) if td5_raw else 0
                assert "普" in td3 or td5_val > 10, f"第 {idx + 1} 行不符合：td3={td3}, td5={td5_raw}"
                valid_count += 1
        spec.right_refresh('生产特征1')
        assert not spec.has_fail_message()
        print(f"符合条件的行数：{valid_count}")

    @allure.story("输入全部数据，添加保存成功")
    # @pytest.mark.run(order=1)
    def test_spec_addall(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        adds = AddsPages(driver)
        input_value = '11测试全部数据'
        spec.click_add_button()
        text_list = [
            '//label[text()="代码"]/following-sibling::div//input',
            '//label[text()="名称"]/following-sibling::div//input',
            '//label[text()="备注"]/following-sibling::div//input',
        ]
        adds.batch_modify_input(text_list, input_value)

        select_list = [
            {"select": '//label[text()="显示颜色"]/following-sibling::div//i',
             "value": '//span[text()="RGB(128,128,255)"]'},
        ]
        adds.batch_modify_select_input(select_list)

        input_num_value = '1'
        num_xpath_list3 = [
            f'//label[text()="{label}{i}"]/following-sibling::div//input'
            for i in range(1, 8)
            for label in ["单批上限", "合批上限", "合批期间"]
        ]

        num_list = [
            '//label[text()="显示顺序"]/following-sibling::div//input',
        ]
        num_list.extend(num_xpath_list3)
        adds.batch_modify_input(num_list, input_num_value)

        select_input_list = [item["select"].replace("//i", "//input") for item in select_list]
        all_value = text_list + select_input_list + num_list
        len_num = len(all_value)
        before_all_value = adds.batch_acquisition_input(all_value)
        spec.click_confirm()
        driver.refresh()
        spec.wait_for_loading_to_disappear()
        num = adds.go_settings_page()
        sleep(1)
        spec.enter_texts(
            '//p[text()="代码"]/ancestor::div[2]//input', input_value
        )
        sleep(1)
        spec.click_button(
            f'(//div[@class="vxe-table--main-wrapper"])[2]//table[@class="vxe-table--body"]//tr/td[2][.//span[text()="{input_value}"]]')
        sleep(1)
        spec.click_edi_button()
        after_all_value = adds.batch_acquisition_input(all_value)
        username = spec.get_find_element_xpath('//label[text()="更新者"]/following-sibling::div//input').get_attribute(
            "value")
        updatatime = spec.get_find_element_xpath(
            '//label[text()="更新时间"]/following-sibling::div//input').get_attribute("value")
        today_str = date.today().strftime('%Y/%m/%d')
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        logging.info(f"before_all_value: {before_all_value}, after_all_value: {after_all_value}")
        ele = spec.finds_elements(By.XPATH,
                                  f'(//div[@class="vxe-table--main-wrapper"])[2]//table[@class="vxe-table--body"]//tr/td[2][.//span[text()="{input_value}"]]')
        if len(ele) == 1:
            spec.click_button(
                f'(//div[@class="vxe-table--main-wrapper"])[2]//table[@class="vxe-table--body"]//tr/td[2][.//span[text()="{input_value}"]]')
            spec.click_del_button()  # 点击删除
            spec.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
            spec.wait_for_loading_to_disappear()
            spec.right_refresh('生产特征1')
        assert before_all_value == after_all_value and username == DateDriver().username and today_str in updatatime and int(
            num) == (int(len_num) + 2)
        assert all(before_all_value), "列表中存在为空或为假值的元素！"
        assert not spec.has_fail_message()

    @allure.story("过滤条件查询，一个不选，显示正常")
    # @pytest.mark.run(order=1)
    def test_spec_select2(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        spec.right_refresh('生产特征1')
        spec.click_button('//p[text()="代码"]/ancestor::div[2]/div[3]//i')
        sleep(1)
        eles = spec.get_find_element_xpath(
            '(//div[@class="vxe-pulldown--panel-wrapper"])//label/span').get_attribute(
            "class")
        if eles == "ivu-checkbox ivu-checkbox-checked":
            spec.click_button('(//div[@class="vxe-pulldown--panel-wrapper"])//label/span')
            spec.click_button('//div[@class="filter-btn-bar"]/button')
        sleep(1)
        spec.click_button('//p[text()="代码"]/ancestor::div[2]//input')
        eles = spec.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        spec.right_refresh('生产特征1')
        assert len(eles) == 0
        assert not spec.has_fail_message()

    @allure.story("过滤条件查询，设置包含条件查询成功")
    # @pytest.mark.run(order=1)
    def test_spec_select3(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = spec.get_find_element_xpath(
            '//div[@class="vxe-table--body-wrapper body--wrapper"]/table[@class="vxe-table--body"]//tr[2]//td[2]'
        ).get_attribute('innerText')
        first_char = name[:1] if name else ""
        spec.click_button('//p[text()="代码"]/ancestor::div[2]/div[3]//i')
        spec.hover("包含")
        sleep(1)
        spec.select_input(first_char)
        sleep(1)
        eles = spec.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        sleep(1)
        list_ = [ele.text for ele in eles]
        spec.right_refresh('生产特征1')
        assert all(first_char in text for text in list_)
        assert not spec.has_fail_message()

    @allure.story("过滤条件查询，设置符合开头查询成功")
    # @pytest.mark.run(order=1)
    def test_spec_select4(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = spec.get_find_element_xpath(
            '//div[@class="vxe-table--body-wrapper body--wrapper"]/table[@class="vxe-table--body"]//tr[2]//td[2]'
        ).get_attribute('innerText')
        first_char = name[:1] if name else ""
        spec.click_button('//p[text()="代码"]/ancestor::div[2]/div[3]//i')
        spec.hover("符合开头")
        sleep(1)
        spec.select_input(first_char)
        sleep(1)
        eles = spec.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        sleep(1)
        list_ = [ele.text for ele in eles]
        spec.right_refresh('生产特征1')
        assert all(str(spec).startswith(first_char) for spec in list_)
        assert not spec.has_fail_message()

    @allure.story("过滤条件查询，设置符合结尾查询成功")
    # @pytest.mark.run(order=1)
    def test_spec_select5(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = spec.get_find_element_xpath(
            '//div[@class="vxe-table--body-wrapper body--wrapper"]/table[@class="vxe-table--body"]//tr[2]//td[2]'
        ).get_attribute('innerText')
        last_char = name[-1:] if name else ""
        spec.click_button('//p[text()="代码"]/ancestor::div[2]/div[3]//i')
        spec.hover("符合结尾")
        sleep(1)
        spec.select_input(last_char)
        sleep(1)
        eles = spec.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        sleep(1)
        list_ = [ele.text for ele in eles]
        spec.right_refresh('生产特征1')
        assert all(str(spec).endswith(last_char) for spec in list_)
        assert not spec.has_fail_message()

    @allure.story("清除筛选效果成功")
    # @pytest.mark.run(order=1)
    def test_spec_clear(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        name = "3"
        sleep(1)
        spec.click_button('//p[text()="代码"]/ancestor::div[2]/div[3]//i')
        spec.hover("包含")
        sleep(1)
        spec.select_input(name)
        sleep(1)
        spec.click_button('//p[text()="代码"]/ancestor::div[2]/div[3]//i')
        spec.hover("清除所有筛选条件")
        sleep(1)
        ele = spec.get_find_element_xpath('//p[text()="代码"]/ancestor::div[2]/div[3]//i').get_attribute(
            "class")
        spec.right_refresh('生产特征1')
        assert ele == "vxe-icon-funnel suffixIcon"
        assert not spec.has_fail_message()

    @allure.story("模拟ctrl+i添加重复")
    # @pytest.mark.run(order=1)
    def test_spec_ctrlIrepeat(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        spec.click_button('//table[@class="vxe-table--body"]//tr[2]//td[2]')
        ActionChains(driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
        ele1 = spec.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]').get_attribute(
            "innerText")
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        message = spec.get_find_element_xpath('//div[text()=" 记录已存在,请检查！ "]').get_attribute("innerText")
        spec.click_button('//div[@class="ivu-modal-footer"]//span[text()="关闭"]')
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert message == '记录已存在,请检查！'
        assert not spec.has_fail_message()

    @allure.story("模拟ctrl+i添加")
    # @pytest.mark.run(order=1)
    def test_spec_ctrlI(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        spec.click_button('//table[@class="vxe-table--body"]//tr[2]//td[2]')
        ActionChains(driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
        spec.click_button('(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]')
        spec.enter_texts('(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]//input', '1没有数据添加')
        sleep(1)
        ele1 = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]//input').get_attribute(
            "value")
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        spec.get_find_message()
        spec.select_input('1没有数据添加')
        ele2 = spec.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[2])[1]').get_attribute(
            "innerText")
        assert ele1 == ele2 == '1没有数据添加'
        assert not spec.has_fail_message()

    @allure.story("模拟ctrl+m修改")
    # @pytest.mark.run(order=1)
    def test_spec_ctrlM(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        spec.click_button('//table[@class="vxe-table--body"]//tr[1]//td[2]')
        ActionChains(driver).key_down(Keys.CONTROL).send_keys('m').key_up(Keys.CONTROL).perform()
        spec.click_button('(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]')
        spec.enter_texts('(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]//input', '1没有数据修改')
        ele1 = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]//input').get_attribute(
            "value")
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        spec.get_find_message()
        spec.select_input('1没有数据修改')
        ele2 = spec.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[2])[1]').get_attribute(
            "innerText")
        assert ele1 == ele2
        assert not spec.has_fail_message()

    @allure.story("模拟多选删除")
    # @pytest.mark.run(order=1)
    def test_spec_shiftdel(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        spec.right_refresh('生产特征1')
        elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]']
        spec.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = spec.get_find_element_xpath(elements[1])
        ActionChains(driver).key_down(Keys.SHIFT).click(cell2).key_up(Keys.SHIFT).perform()
        sleep(1)
        ActionChains(driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
        spec.click_button('(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]')
        spec.enter_texts('(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]//input', '1没有数据修改1')
        sleep(2)
        spec.click_button('(//table[@class="vxe-table--body"]//tr[2]/td[2])[2]')
        spec.click_button('(//table[@class="vxe-table--body"]//tr[2]/td[2])[2]')
        spec.enter_texts('(//table[@class="vxe-table--body"]//tr[2]/td[2])[2]//input', '1没有数据修改12')
        sleep(1)
        ele1 = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]').text
        ele2 = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[2]/td[2])[2]//input').get_attribute("value")
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        spec.get_find_message()
        spec.select_input('1没有数据修改1')
        ele11 = spec.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[2])[1]').get_attribute(
            "innerText")
        ele22 = spec.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[2]/td[2])[1]').get_attribute(
            "innerText")
        assert ele1 == ele11 and ele2 == ele22
        assert not spec.has_fail_message()
        spec.select_input('1没有数据修改')
        before_data = spec.get_find_element_xpath('(//span[contains(text(),"条记录")])[1]').text
        before_count = int(re.search(r'\d+', before_data).group())
        elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[3]//td[1])[2]']
        spec.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = spec.get_find_element_xpath(elements[2])
        ActionChains(driver).key_down(Keys.SHIFT).click(cell2).key_up(Keys.SHIFT).perform()
        sleep(1)
        spec.click_del_button()
        spec.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        message = spec.get_find_message()
        spec.wait_for_loading_to_disappear()
        after_data = spec.get_find_element_xpath('(//span[contains(text(),"条记录")])[1]').text
        after_count = int(re.search(r'\d+', after_data).group())
        assert message == "删除成功！"
        assert before_count - after_count == 3, f"删除失败: 删除前 {before_count}, 删除后 {after_count}"
        assert not spec.has_fail_message()

    @allure.story("模拟ctrl+c复制可查询")
    # @pytest.mark.run(order=1)
    def test_spec_ctrlC(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        spec.right_refresh('生产特征1')
        spec.click_button('//table[@class="vxe-table--body"]//tr[2]//td[2]')
        before_data = spec.get_find_element_xpath('//table[@class="vxe-table--body"]//tr[2]//td[2]').text
        sleep(1)
        ActionChains(driver).key_down(Keys.CONTROL).send_keys('c').key_up(Keys.CONTROL).perform()
        spec.click_button('//p[text()="代码"]/ancestor::div[2]//input')
        sleep(1)
        ActionChains(driver).key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
        sleep(1)
        eles = spec.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr[2]//td[2]')
        eles = [ele.text for ele in eles]
        spec.right_refresh('生产特征1')
        assert all(before_data in ele for ele in eles)
        assert not spec.has_fail_message()

    @allure.story("模拟Shift+点击可多选ctrl+i添加")
    # @pytest.mark.run(order=1)
    def test_spec_shift(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]']
        spec.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = spec.get_find_element_xpath(elements[1])
        ActionChains(driver).key_down(Keys.SHIFT).click(cell2).key_up(Keys.SHIFT).perform()
        sleep(1)
        ActionChains(driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
        num = spec.finds_elements(By.XPATH, '(//table[@class="vxe-table--body"])[last()]//tr')
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert len(num) == 2
        assert not spec.has_fail_message()

    @allure.story("模拟Shift+点击可多选ctrl+m编辑")
    # @pytest.mark.run(order=1)
    def test_spec_ctrls(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]']
        spec.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = spec.get_find_element_xpath(elements[1])
        ActionChains(driver).key_down(Keys.CONTROL).click(cell2).key_up(Keys.CONTROL).perform()
        sleep(1)
        ActionChains(driver).key_down(Keys.CONTROL).send_keys('m').key_up(Keys.CONTROL).perform()
        num = spec.finds_elements(By.XPATH, '(//table[@class="vxe-table--body"])[last()]//tr')
        spec.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        message = spec.get_find_message()
        assert len(num) == 2 and message == "保存成功"
        assert not spec.has_fail_message()

    @allure.story("删除测试数据成功，删除布局成功")
    # @pytest.mark.run(order=1)
    def test_spec_delsuccess1(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        layout = "测试布局A"

        value = ['111', '1测试A', '1111111111111111333311222211112222211111111133331111111444441111111111111111111111111111111111111111']
        spec.del_all(value, '//p[text()="代码"]/ancestor::div[2]//input')

        try:
            spec.del_layout(layout)
        except TimeoutException:
            print(f"布局 '{layout}' 可能不存在或已被删除")
        spec.right_refresh('生产特征1')
        sleep(1)
        data = [
            driver.find_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{v}"]]]/td[2]')
            for v in value[:3]
        ]
        # 再次查找页面上是否有目标 div，以验证是否删除成功
        after_layout = driver.find_elements(
            By.XPATH, f'//div[@class="tabsDivItemCon"]/div[text()=" {layout} "]'
        )
        assert all(len(elements) == 0 for elements in data)
        assert 0 == len(after_layout)
        assert not spec.has_fail_message()

    @allure.story("生产特征2增删查改")
    # @pytest.mark.run(order=1)
    def test_spec_spec2(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        list_name = ['1测试生产特征22', '1测试生产特征2']
        after_name = '1修改生产特征22'
        spec.click_button('//div[text()=" 生产特征1 "]')
        spec.click_button('//div[div[text()=" 生产特征1 "]]/span')
        spec.click_spec_num(2)
        add1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
        add2 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        add3 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(add2) == 0:
            spec.add_spec_data(list_name[1])
        if len(add1) == 0 and len(add3) == 0:
            spec.add_spec_data(list_name[0])
            ele0 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
            assert len(ele0) == 1
        ele1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        assert len(ele1) == 1

        edit = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(edit) == 0:
            spec.edit_spec_data(list_name[0], after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 1

        spec.select_spec_data(after_name)
        speccode = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"])[2]//tr[1]/td[2]'
        ).text
        # 定位第二行没有数据
        speccode2 = driver.find_elements(
            By.XPATH,
            '(//table[contains(@class, "vxe-table--body")])[2]//tr[2]/td[2]',
        )
        assert speccode == after_name and len(speccode2) == 0

        spec.del_spec_data(after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 0

        ele = spec.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not spec.has_fail_message()

    @allure.story("生产特征3增删查改")
    # @pytest.mark.run(order=1)
    def test_spec_spec3(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        list_name = ['1测试生产特征33', '1测试生产特征3']
        after_name = '1修改生产特征33'
        spec.click_button('//div[text()=" 生产特征2 "]')
        spec.click_button('//div[div[text()=" 生产特征2 "]]/span')
        spec.click_spec_num(3)
        add1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
        add2 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        add3 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(add2) == 0:
            spec.add_spec_data(list_name[1])
        if len(add1) == 0 and len(add3) == 0:
            spec.add_spec_data(list_name[0])
            ele0 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
            assert len(ele0) == 1
        ele1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        assert len(ele1) == 1

        edit = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(edit) == 0:
            spec.edit_spec_data(list_name[0], after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 1

        spec.select_spec_data(after_name)
        speccode = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"])[2]//tr[1]/td[2]'
        ).text
        # 定位第二行没有数据
        speccode2 = driver.find_elements(
            By.XPATH,
            '(//table[contains(@class, "vxe-table--body")])[2]//tr[2]/td[2]',
        )
        assert speccode == after_name and len(speccode2) == 0

        spec.del_spec_data(after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 0

        ele = spec.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not spec.has_fail_message()

    @allure.story("生产特征4增删查改")
    # @pytest.mark.run(order=1)
    def test_spec_spec4(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        list_name = ['1测试生产特征44', '1测试生产特征4']
        after_name = '1修改生产特征44'
        spec.click_button('//div[text()=" 生产特征3 "]')
        spec.click_button('//div[div[text()=" 生产特征3 "]]/span')
        spec.click_spec_num(4)
        add1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
        add2 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        add3 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(add2) == 0:
            spec.add_spec_data(list_name[1])
        if len(add1) == 0 and len(add3) == 0:
            spec.add_spec_data(list_name[0])
            ele0 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
            assert len(ele0) == 1
        ele1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        assert len(ele1) == 1

        edit = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(edit) == 0:
            spec.edit_spec_data(list_name[0], after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 1

        spec.select_spec_data(after_name)
        speccode = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"])[2]//tr[1]/td[2]'
        ).text
        # 定位第二行没有数据
        speccode2 = driver.find_elements(
            By.XPATH,
            '(//table[contains(@class, "vxe-table--body")])[2]//tr[2]/td[2]',
        )
        assert speccode == after_name and len(speccode2) == 0

        spec.del_spec_data(after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 0

        ele = spec.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not spec.has_fail_message()

    @allure.story("生产特征5增删查改")
    # @pytest.mark.run(order=1)
    def test_spec_spec5(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        list_name = ['1测试生产特征55', '1测试生产特征5']
        after_name = '1修改生产特征55'
        spec.click_button('//div[text()=" 生产特征4 "]')
        spec.click_button('//div[div[text()=" 生产特征4 "]]/span')
        spec.click_spec_num(5)
        add1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
        add2 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        add3 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(add2) == 0:
            spec.add_spec_data(list_name[1])
        if len(add1) == 0 and len(add3) == 0:
            spec.add_spec_data(list_name[0])
            ele0 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
            assert len(ele0) == 1
        ele1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        assert len(ele1) == 1

        edit = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(edit) == 0:
            spec.edit_spec_data(list_name[0], after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 1

        spec.select_spec_data(after_name)
        speccode = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"])[2]//tr[1]/td[2]'
        ).text
        # 定位第二行没有数据
        speccode2 = driver.find_elements(
            By.XPATH,
            '(//table[contains(@class, "vxe-table--body")])[2]//tr[2]/td[2]',
        )
        assert speccode == after_name and len(speccode2) == 0

        spec.del_spec_data(after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 0

        ele = spec.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not spec.has_fail_message()

    @allure.story("生产特征6增删查改")
    # @pytest.mark.run(order=1)
    def test_spec_spec6(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        list_name = ['1测试生产特征66', '1测试生产特征6']
        after_name = '1修改生产特征66'
        spec.click_button('//div[text()=" 生产特征5 "]')
        spec.click_button('//div[div[text()=" 生产特征5 "]]/span')
        spec.click_spec_num(6)
        add1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
        add2 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        add3 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(add2) == 0:
            spec.add_spec_data(list_name[1])
        if len(add1) == 0 and len(add3) == 0:
            spec.add_spec_data(list_name[0])
            ele0 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
            assert len(ele0) == 1
        ele1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        assert len(ele1) == 1

        edit = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(edit) == 0:
            spec.edit_spec_data(list_name[0], after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 1

        spec.select_spec_data(after_name)
        speccode = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"])[2]//tr[1]/td[2]'
        ).text
        # 定位第二行没有数据
        speccode2 = driver.find_elements(
            By.XPATH,
            '(//table[contains(@class, "vxe-table--body")])[2]//tr[2]/td[2]',
        )
        assert speccode == after_name and len(speccode2) == 0

        spec.del_spec_data(after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 0

        ele = spec.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not spec.has_fail_message()

    @allure.story("生产特征7增删查改")
    # @pytest.mark.run(order=1)
    def test_spec_spec7(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        list_name = ['1测试生产特征77', '1测试生产特征7']
        after_name = '1修改生产特征77'
        spec.click_button('//div[text()=" 生产特征6 "]')
        spec.click_button('//div[div[text()=" 生产特征6 "]]/span')
        spec.click_spec_num(7)
        add1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
        add2 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        add3 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(add2) == 0:
            spec.add_spec_data(list_name[1])
        if len(add1) == 0 and len(add3) == 0:
            spec.add_spec_data(list_name[0])
            ele0 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
            assert len(ele0) == 1
        ele1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        assert len(ele1) == 1

        edit = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(edit) == 0:
            spec.edit_spec_data(list_name[0], after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 1

        spec.select_spec_data(after_name)
        speccode = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"])[2]//tr[1]/td[2]'
        ).text
        # 定位第二行没有数据
        speccode2 = driver.find_elements(
            By.XPATH,
            '(//table[contains(@class, "vxe-table--body")])[2]//tr[2]/td[2]',
        )
        assert speccode == after_name and len(speccode2) == 0

        spec.del_spec_data(after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 0

        ele = spec.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not spec.has_fail_message()

    @allure.story("生产特征8增删查改")
    # @pytest.mark.run(order=1)
    def test_spec_spec8(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        list_name = ['1测试生产特征88', '1测试生产特征8']
        after_name = '1修改生产特征88'
        spec.click_button('//div[text()=" 生产特征7 "]')
        spec.click_button('//div[div[text()=" 生产特征7 "]]/span')
        spec.click_spec_num(8)
        add1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
        add2 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        add3 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(add2) == 0:
            spec.add_spec_data(list_name[1])
        if len(add1) == 0 and len(add3) == 0:
            spec.add_spec_data(list_name[0])
            ele0 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
            assert len(ele0) == 1
        ele1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        assert len(ele1) == 1

        edit = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(edit) == 0:
            spec.edit_spec_data(list_name[0], after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 1

        spec.select_spec_data(after_name)
        speccode = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"])[2]//tr[1]/td[2]'
        ).text
        # 定位第二行没有数据
        speccode2 = driver.find_elements(
            By.XPATH,
            '(//table[contains(@class, "vxe-table--body")])[2]//tr[2]/td[2]',
        )
        assert speccode == after_name and len(speccode2) == 0

        spec.del_spec_data(after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 0

        ele = spec.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not spec.has_fail_message()

    @allure.story("生产特征9增删查改")
    # @pytest.mark.run(order=1)
    def test_spec_spec9(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        list_name = ['1测试生产特征99', '1测试生产特征9']
        after_name = '1修改生产特征99'
        spec.click_button('//div[text()=" 生产特征8 "]')
        spec.click_button('//div[div[text()=" 生产特征8 "]]/span')
        spec.click_spec_num(9)
        add1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
        add2 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        add3 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(add2) == 0:
            spec.add_spec_data(list_name[1])
        if len(add1) == 0 and len(add3) == 0:
            spec.add_spec_data(list_name[0])
            ele0 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
            assert len(ele0) == 1
        ele1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        assert len(ele1) == 1

        edit = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(edit) == 0:
            spec.edit_spec_data(list_name[0], after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 1

        spec.select_spec_data(after_name)
        speccode = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"])[2]//tr[1]/td[2]'
        ).text
        # 定位第二行没有数据
        speccode2 = driver.find_elements(
            By.XPATH,
            '(//table[contains(@class, "vxe-table--body")])[2]//tr[2]/td[2]',
        )
        assert speccode == after_name and len(speccode2) == 0

        spec.del_spec_data(after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 0

        ele = spec.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not spec.has_fail_message()

    @allure.story("生产特征10增删查改")
    # @pytest.mark.run(order=1)
    def test_spec_spec10(self, login_to_spec1):
        driver = login_to_spec1  # WebDriver 实例
        spec = Spec1Page(driver)  # 用 driver 初始化 Spec1Page
        list_name = ['1测试生产特征100', '1测试生产特征10']
        after_name = '1修改生产特征10'
        spec.click_button('//div[text()=" 生产特征9 "]')
        spec.click_button('//div[div[text()=" 生产特征9 "]]/span')
        spec.click_spec_num(10)
        add1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
        add2 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        add3 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(add2) == 0:
            spec.add_spec_data(list_name[1])
        if len(add1) == 0 and len(add3) == 0:
            spec.add_spec_data(list_name[0])
            ele0 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[0]}"]]]/td[2]')
            assert len(ele0) == 1
        ele1 = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{list_name[1]}"]]]/td[2]')
        assert len(ele1) == 1

        edit = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        if len(edit) == 0:
            spec.edit_spec_data(list_name[0], after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 1

        spec.select_spec_data(after_name)
        speccode = spec.get_find_element_xpath(
            '(//table[@class="vxe-table--body"])[2]//tr[@class="vxe-body--row"][1]/td[2]'
        ).text
        # 定位第二行没有数据
        speccode2 = driver.find_elements(
            By.XPATH,
            '(//table[contains(@class, "vxe-table--body")])[2]//tr[@class="vxe-body--row"][2]/td[2]',
        )
        assert speccode == after_name and len(speccode2) == 0

        spec.del_spec_data(after_name)
        ele = spec.finds_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{after_name}"]]]/td[2]')
        assert len(ele) == 0

        ele = spec.finds_elements(By.XPATH, '//i[@class="ivu-icon ivu-icon-ios-close-circle"]')
        assert len(ele) == 0
        assert not spec.has_fail_message()
