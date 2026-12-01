import logging
import random
import re
from datetime import date
from time import sleep

import allure
import pytest
from selenium import webdriver
from selenium.common import WebDriverException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from Pages.materialPage.warehouseLocation_page import WarehouseLocationPage
from Pages.itemsPage.login_page import LoginPage
from Utils.data_driven import DateDriver
from Utils.driver_manager import create_driver, safe_quit, all_driver_instances, capture_screenshot


@pytest.fixture(scope="module")
def login_to_item():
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
        page.click_button('(//span[text()="物控管理"])[1]')  # 点击计划管理
        page.click_button('(//span[text()="物控业务数据"])[1]')  # 点击计划基础数据
        page.click_button('(//span[text()="未领料明细"])[1]')  # 点击物品
        page.wait_for_loading_to_disappear()
        yield driver  # 提供给测试用例使用
    finally:
        if driver:
            safe_quit(driver)


@allure.feature("未领料明细测试用例")
@pytest.mark.run(order=119)
class TestItemPage:
    @pytest.fixture(autouse=True)
    def setup(self, login_to_item):
        self.driver = login_to_item
        self.item = WarehouseLocationPage(self.driver)
        self.custom_xpath_list = [
            f'//div[span[text()=" 自定义字符{i} "]]/following-sibling::div//input'
            for i in range(1, 6)
        ]
        self.num_xpath_list1 = [
            f'//div[span[text()=" 自定义数字{i} "]]/following-sibling::div//input'
            for i in range(1, 6)
        ]
        self.data_xpath_list1 = [
            f'//div[span[text()=" 自定义日期{i} "]]/following-sibling::div//input'
            for i in range(1, 6)
        ]
        # 必填输入框xpath
        self.req_input_xpath_list = [
            '//div[span[text()=" 需求来源编码 "]]/following-sibling::div//input',
            '//div[span[text()=" 订单代码 "]]/following-sibling::div//input',
            '//div[span[text()=" 需求日期 "]]/following-sibling::div//input',
            '//div[span[text()=" 需求数量 "]]/following-sibling::div//input',
            '//div[span[text()=" 未领料数量 "]]/following-sibling::div//input',
            '//div[span[text()=" 已发料数量 "]]/following-sibling::div//input',
            '//div[span[text()=" 父项料号 "]]/following-sibling::div//i',
            '//div[span[text()=" 子项料号 "]]/following-sibling::div//i',
        ]

        # 全部新增输入框xpath
        self.all_input_xpath_list = [
            '//div[span[text()=" 需求来源编码 "]]/following-sibling::div//input',
            '//div[span[text()=" 订单代码 "]]/following-sibling::div//input',
            '//div[span[text()=" 父项料号 "]]/following-sibling::div//input',
            '//div[span[text()=" 父项单位 "]]/following-sibling::div//input',
            '//div[span[text()=" 子项料号 "]]/following-sibling::div//input',
            '//div[span[text()=" 子项单位 "]]/following-sibling::div//input',
            '//div[span[text()=" 位号 "]]/following-sibling::div//input',
            '//div[span[text()=" 备注 "]]/following-sibling::div//input',
        ]
        self.all_input_xpath_list += self.custom_xpath_list

        # 全部新增数值输入框xpath
        self.all_num_input_xpath_list = [
            '//div[span[text()=" 需求数量 "]]/following-sibling::div//input',
            '//div[span[text()=" 未领料数量 "]]/following-sibling::div//input',
            '//div[span[text()=" 已发料数量 "]]/following-sibling::div//input',
            '//div[span[text()=" 损耗率 "]]/following-sibling::div//input',
        ]
        self.all_num_input_xpath_list += self.num_xpath_list1

        # 全部新增日期xpath
        self.all_date_xpath_list = [
            '//div[span[text()=" 需求日期 "]]/following-sibling::div//input',
            '//div[span[text()=" 发料日期 "]]/following-sibling::div//input',
        ]
        self.all_date_xpath_list += self.data_xpath_list1

        self.click_list = [
            '//div[span[text()=" 是否专属料 "]]/following-sibling::label/span',
        ]

    @allure.story("添加未领料明细信息 不填写数据点击确认 不允许提交")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_addfail(self, login_to_item):
        # 点击新增按钮
        self.item.click_add_button()
        # 点击确定
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sleep(1)
        # 声明必填项的xpath和判断的边框颜色
        color_value = "rgb(255, 0, 0)"
        # 获取必填项公共方法判断颜色的结果
        val = self.item.add_none([
            "//div[@id='p34nag46-7evf']//input",
            "//div[@id='x1k7t87i-tvc3']//input",
            "//div[@id='hpjqsv1m-5607']//input",
            "//div[@id='ywz9q11i-sp3b']//input",
            "//div[@id='ctfddy1k-hbmj']//div[2]"
        ], color_value)
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert val
        assert not self.item.has_fail_message()

    @allure.story("添加未领料明细信息，有多个必填只填写一项，不允许提交")
    # @pytest.mark.run(order=2)
    def test_unpickedMaterialDetails_addcodefail(self, login_to_item):
        sleep(3)
        divs = self.driver.find_elements(By.CLASS_NAME, "tabsDivItem")
        find_layout = self.driver.find_elements(By.XPATH, '//div[text()=" 测试布局A "]')
        if len(find_layout) == 0 and len(divs) > 1:
            layout = "测试布局A"
            self.item.add_layout(layout)
        # 点击新增按钮
        self.item.click_add_button()
        # 输入第一个必填项
        self.item.enter_texts("//div[@id='p34nag46-7evf']//input", "text1231")
        # 点击确定
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sleep(1)
        # 声明必填项的xpath和判断的边框颜色
        xpath_list = [
            "//div[@id='ywz9q11i-sp3b']//input",
            "//div[@id='x1k7t87i-tvc3']//input"
        ]
        color_value = "rgb(255, 0, 0)"
        # 获取必填项公共方法判断颜色的结果
        val = self.item.add_none(xpath_list, color_value)
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert val
        assert not self.item.has_fail_message()

    @allure.story("添加必填数据成功")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_addsuccess(self, login_to_item):

        text_str = "1测试数据A"
        date_str = "2025/07/23 00:00:00"
        self.item.click_add_button()  # 检查点击添加
        sleep(1)
        self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[-2:],
                                           '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
        self.item.batch_modify_inputs(self.req_input_xpath_list[:2], text_str)
        self.item.batch_modify_inputs([self.req_input_xpath_list[2]], date_str)
        self.item.batch_modify_inputs(self.req_input_xpath_list[3:6], '100')

        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        ele = self.item.finds_elements(By.XPATH,
                                       f'//table[@class="vxe-table--body"]//tr/td[2]//span[text()="{text_str}"]')
        assert len(ele) == 1
        assert not self.item.has_fail_message()

    @allure.story("添加数据重复")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_addrepeat(self, login_to_item):

        text_str = "1测试数据A"
        date_str = "2025/07/23 00:00:00"
        self.item.click_add_button()  # 检查点击添加
        sleep(1)
        self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[-2:],
                                           '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
        self.item.batch_modify_inputs(self.req_input_xpath_list[:2], text_str)
        self.item.batch_modify_inputs([self.req_input_xpath_list[2]], date_str)
        self.item.batch_modify_inputs(self.req_input_xpath_list[3:6], '100')
        # 点击确定
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sleep(1)
        # 获取重复弹窗文字
        error_popup = self.item.get_find_element_xpath(
            '//div[text()=" 记录已存在,请检查！ "]'
        ).text
        self.item.click_button('//button[@type="button"]/span[text()="关闭"]')
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert (
            error_popup == "记录已存在,请检查！"
        ), f"预期数据是记录已存在,请检查，实际得到{error_popup}"
        assert not self.item.has_fail_message()

    @allure.story("取消删除数据")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_delcancel(self, login_to_item):
        text_str = "1测试数据A"
        # 定位内容为‘111’的行
        self.item.click_button(f'//tr[./td[2][.//span[text()="{text_str}"]]]/td[2]')
        self.item.click_del_button()  # 点击删除
        sleep(1)
        # 点击取消
        self.item.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="取消"]')
        sleep(1)
        # 定位内容为‘111’的行
        itemdata = self.item.get_find_element_xpath(
            f'//tr[./td[2][.//span[text()="{text_str}"]]]/td[2]'
        ).text
        assert itemdata == text_str, f"预期{itemdata}"
        assert not self.item.has_fail_message()

    @allure.story("添加测试数据")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_addsuccess1(self, login_to_item):

        text_str = "1测试数据B"
        date_str = "2025/07/23 00:00:00"
        self.item.click_add_button()  # 检查点击添加
        sleep(1)
        self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[-2:],
                                           '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
        self.item.batch_modify_inputs(self.req_input_xpath_list[:2], text_str)
        self.item.batch_modify_inputs([self.req_input_xpath_list[2]], date_str)
        self.item.batch_modify_inputs(self.req_input_xpath_list[3:6], '100')

        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        ele = self.item.finds_elements(By.XPATH,
                                       f'//table[@class="vxe-table--body"]//tr/td[2]//span[text()="{text_str}"]')
        assert len(ele) == 1
        assert not self.item.has_fail_message()

    @allure.story("修改测试数据成功")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_editcodesuccess(self, login_to_item):

        # 输入框要修改的值
        text_str = "1测试数据C"
        date_str = "2025/07/25 00:00:00"
        # 输入框的xpath


        # 选中刚刚新增的测试数据
        self.item.click_button(f'//tr[./td[2][.//span[text()="1测试数据B"]]]/td[2]')
        # 点击修改按钮
        self.item.click_edi_button()
        # 批量修改输入框
        self.item.batch_modify_inputs(self.req_input_xpath_list[:2], text_str)
        # 点击确定
        before_values = self.item.batch_acquisition_inputs(self.req_input_xpath_list)
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        self.item.click_button(f'//tr[./td[2][.//span[text()="{text_str}"]]]/td[2]')
        self.item.click_edi_button()
        after_values = self.item.batch_acquisition_inputs(self.req_input_xpath_list)
        sleep(1)
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert before_values == after_values
        assert not self.item.has_fail_message()

    @allure.story("修改数据重复")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_editrepeat(self, login_to_item):

        # 选中1测试A工厂代码
        self.item.click_button('//tr[./td[2][.//span[text()="1测试数据C"]]]/td[2]')
        # 点击修改按钮
        self.item.click_edi_button()

        # 物料代码等输入111
        text_str = "1测试数据A"
        self.item.batch_modify_inputs(self.req_input_xpath_list[:2], text_str)
        # 点击确定
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sleep(1)
        # 获取重复弹窗文字
        error_popup = self.item.get_find_element_xpath(
            '//div[text()=" 记录已存在,请检查！ "]'
        ).text
        self.item.click_button('//button[@type="button"]/span[text()="关闭"]')
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert error_popup == "记录已存在,请检查！", f"预期数据{error_popup}"
        assert not self.item.has_fail_message()

    @allure.story("删除数据成功")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_delsuccess1(self, login_to_item):
        # 定位内容为‘111’的行
        self.item.click_button('//tr[./td[2][.//span[text()="1测试数据C"]]]/td[2]')
        self.item.click_del_button()  # 点击删除
        sleep(1)
        # 点击确定
        self.item.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        self.item.click_ref_button()
        sleep(1)
        # 定位内容为‘111’的行
        itemdata = self.driver.find_elements(
            By.XPATH, '//tr[./td[2][.//span[text()="1测试数据C"]]]/td[2]'
        )
        assert len(itemdata) == 0
        assert not self.item.has_fail_message()

    @allure.story("编辑全部选项成功")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_editnamesuccess(self, login_to_item):
        input_value = '11测试全部数据'
        # 输入框要修改的值
        text_str = "111"
        date_str = "2025/07/23 00:00:00"

        # 选中编辑数据
        self.item.click_button('//tr[./td[2][.//span[text()="1测试数据A"]]]/td[2]')
        # 点击修改按钮
        self.item.click_edi_button()
        self.item.batch_modify_inputs(self.all_input_xpath_list, input_value)
        self.item.batch_modify_inputs(self.all_date_xpath_list, date_str)
        self.item.batch_modify_inputs(self.all_num_input_xpath_list, text_str)
        self.item.batch_click_input(self.click_list)

        all_value = self.all_input_xpath_list + self.all_date_xpath_list + self.all_num_input_xpath_list
        all_click = len(self.click_list)
        len_num = len(all_value)
        before_all_value = self.item.batch_acquisition_inputs(all_value)
        before_click_class = self.item.get_checkbox_value(self.click_list)
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        self.item.right_refresh('未领料明细')
        self.item.wait_for_loading_to_disappear()
        num = self.item.go_settings_page()
        sleep(1)
        self.item.select_input('需求来源编码', input_value)
        sleep(1)
        self.item.click_button(
            f'(//div[@class="vxe-table--main-wrapper"])[2]//table[@class="vxe-table--body"]//tr/td[2][.//span[text()="{input_value}"]]')
        sleep(1)
        self.item.click_edi_button()
        after_all_value = self.item.batch_acquisition_inputs(all_value)
        after_click_class = self.item.get_checkbox_value(self.click_list)
        username = self.item.get_find_element_xpath(
            '//div[span[text()=" 更新者 "]]/following-sibling::div//input').get_attribute(
            "value")
        updatatime = self.item.get_find_element_xpath(
            '//div[span[text()=" 更新时间 "]]/following-sibling::div//input').get_attribute("value")
        today_str = date.today().strftime('%Y/%m/%d')
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        logging.info(f"before_all_value: {before_all_value}, after_all_value: {after_all_value}")
        ele = self.item.finds_elements(By.XPATH,
                                       f'(//div[@class="vxe-table--main-wrapper"])[2]//table[@class="vxe-table--body"]//tr/td[2][.//span[text()="{input_value}"]]')
        if len(ele) == 1:
            self.item.click_button(
                f'(//div[@class="vxe-table--main-wrapper"])[2]//table[@class="vxe-table--body"]//tr/td[2][.//span[text()="{input_value}"]]')
            self.item.click_del_button()  # 点击删除
            self.item.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
            self.item.get_find_message()
            self.item.wait_for_loading_to_disappear()
            self.item.right_refresh('未领料明细')
        assert before_all_value == after_all_value and username == DateDriver().username and today_str in updatatime and int(
            num) == (int(len_num) + int(all_click) + 2) and after_click_class == before_click_class
        assert all(before_all_value), "列表中存在为空或为假值的元素！"
        assert not self.item.has_fail_message()

    @allure.story("新增全部数据测试")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_add_success(self, login_to_item):
        input_value = '11测试全部数据'
        # 输入框要修改的值
        text_str = "111"
        # 日期要修改的值
        date_str = "2025/07/17 00:00:00"
        self.item.click_add_button()  # 点击添加
        self.item.batch_modify_inputs(self.all_input_xpath_list, input_value)
        self.item.batch_modify_inputs(self.all_date_xpath_list, date_str)
        self.item.batch_modify_inputs(self.all_num_input_xpath_list, text_str)
        self.item.batch_click_input(self.click_list)

        all_value = self.all_input_xpath_list + self.all_date_xpath_list + self.all_num_input_xpath_list
        all_click = len(self.click_list)
        len_num = len(all_value)
        before_all_value = self.item.batch_acquisition_inputs(all_value)
        before_click_class = self.item.get_checkbox_value(self.click_list)
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        self.item.right_refresh('未领料明细')
        self.item.wait_for_loading_to_disappear()
        num = self.item.go_settings_page()
        sleep(1)
        self.item.select_input('需求来源编码', input_value)
        sleep(1)
        self.item.click_button(
            f'(//div[@class="vxe-table--main-wrapper"])[2]//table[@class="vxe-table--body"]//tr/td[2][.//span[text()="{input_value}"]]')
        sleep(1)
        self.item.click_edi_button()
        after_all_value = self.item.batch_acquisition_inputs(all_value)
        after_click_class = self.item.get_checkbox_value(self.click_list)
        username = self.item.get_find_element_xpath(
            '//div[span[text()=" 更新者 "]]/following-sibling::div//input').get_attribute(
            "value")
        updatatime = self.item.get_find_element_xpath(
            '//div[span[text()=" 更新时间 "]]/following-sibling::div//input').get_attribute("value")
        today_str = date.today().strftime('%Y/%m/%d')
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        logging.info(f"before_all_value: {before_all_value}, after_all_value: {after_all_value}")
        ele = self.item.finds_elements(By.XPATH,
                                       f'(//div[@class="vxe-table--main-wrapper"])[2]//table[@class="vxe-table--body"]//tr/td[2][.//span[text()="{input_value}"]]')
        if len(ele) == 1:
            self.item.click_button(
                f'(//div[@class="vxe-table--main-wrapper"])[2]//table[@class="vxe-table--body"]//tr/td[2][.//span[text()="{input_value}"]]')
            self.item.click_del_button()  # 点击删除
            self.item.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
            self.item.get_find_message()
            self.item.wait_for_loading_to_disappear()
            self.item.right_refresh('未领料明细')
        assert before_all_value == after_all_value and username == DateDriver().username and today_str in updatatime and int(
            num) == (int(len_num) + int(all_click) + 2) and after_click_class == before_click_class
        assert all(before_all_value), "列表中存在为空或为假值的元素！"
        assert not self.item.has_fail_message()

    @allure.story("新增多条数据")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_adds(self, login_to_item):
        # 输入框要修改的值
        text_str = "1测试数据1"
        date_str = "2025/07/25 00:00:00"
        sleep(1)
        self.item.click_add_button()  # 检查点击添加
        sleep(1)
        self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[-2:],
                                           '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
        self.item.batch_modify_inputs(self.req_input_xpath_list[:2], text_str)
        self.item.batch_modify_inputs([self.req_input_xpath_list[2]], date_str)
        self.item.batch_modify_inputs(self.req_input_xpath_list[3:6], '100')

        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        ele = self.item.finds_elements(By.XPATH,
                                       f'//table[@class="vxe-table--body"]//tr/td[2]//span[text()="{text_str}"]')
        assert len(ele) == 1
        sleep(2)
        # 输入框要修改的值
        text_str = "1测试数据2"
        date_str = "2025/07/23 00:00:00"
        sleep(1)
        self.item.click_add_button()  # 检查点击添加
        sleep(1)
        self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[-2:],
                                           '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
        self.item.batch_modify_inputs(self.req_input_xpath_list[:2], text_str)
        self.item.batch_modify_inputs([self.req_input_xpath_list[2]], date_str)
        self.item.batch_modify_inputs(self.req_input_xpath_list[3:6], '100')

        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        ele = self.item.finds_elements(By.XPATH,
                                       f'//table[@class="vxe-table--body"]//tr/td[2]//span[text()="{text_str}"]')
        assert len(ele) == 1
        assert not self.item.has_fail_message()

    @allure.story("查询测试数据成功")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_selectcodesuccess(self, login_to_item):
        driver = login_to_item  # WebDriver 实例
        item = WarehouseLocationPage(driver)  # 用 driver 初始化 ItemPage
        name = item.get_find_element_xpath('//table[@class="vxe-table--body"]//tr[2]//td[2]').text

        # 点击查询
        item.click_sel_button()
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
        # 点击工厂代码
        item.click_button('//div[text()="需求来源编码" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击比较关系框
        item.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[5]//input'
        )
        sleep(1)
        # 点击=
        item.click_button('//div[text()="=" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击输入数值
        item.enter_texts(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[6]//input',
            name,
        )
        sleep(1)

        # 点击确认
        item.click_select_button()
        eles = item.finds_elements(By.XPATH, '(//table[@class="vxe-table--body"])[2]//tr/td[2]')
        eles = [ele.text for ele in eles]
        assert all(name == ele for ele in eles)
        assert not item.has_fail_message()

    @allure.story("没有数据时显示正常")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_selectnodatasuccess(self, login_to_item):

        # 点击查询
        self.item.click_sel_button()
        sleep(1)
        # 定位名称输入框
        element_to_double_click = self.driver.find_element(
            By.XPATH,
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[4]',
        )
        # 创建一个 ActionChains 对象
        actions = ActionChains(self.driver)
        # 双击命令
        actions.double_click(element_to_double_click).perform()
        sleep(1)
        # 点击交付单号
        self.item.click_button('//div[text()="需求来源编码" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击比较关系框
        self.item.click_button(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[5]//input'
        )
        sleep(1)
        # 点击=
        self.item.click_button('//div[text()="=" and contains(@optid,"opt_")]')
        sleep(1)
        # 点击输入数值
        self.item.enter_texts(
            '(//div[@class="vxe-table--render-wrapper"])[3]/div[1]/div[2]//tr[1]/td[6]//input',
            "没有数据",
        )
        sleep(1)

        # 点击确认
        self.item.click_select_button()
        itemcode = self.driver.find_elements(
            By.XPATH,
            '(//table[contains(@class, "vxe-table--body")])[2]//tr[1]/td[2]',
        )
        # 点击刷新
        self.item.click_ref_button()
        assert len(itemcode) == 0
        assert not self.item.has_fail_message()

    @allure.story("过滤条件查询，一个不选，显示正常")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_select2(self, login_to_item):
        self.item.click_button('//div[div[span[text()=" 需求来源编码"]]]//i[contains(@class,"suffixIcon")]')
        sleep(1)
        eles = self.item.get_find_element_xpath(
            '(//div[@class="vxe-pulldown--panel-wrapper"])//label/span').get_attribute(
            "class")
        if eles == "ivu-checkbox ivu-checkbox-checked":
            self.item.click_button('(//div[@class="vxe-pulldown--panel-wrapper"])//label/span')
            self.item.click_button('//div[@class="filter-btn-bar"]/button')
        sleep(1)
        self.item.click_button('//div[div[span[text()=" 需求来源编码"]]]//input')
        eles = self.item.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        self.item.right_refresh('未领料明细')
        assert len(eles) == 0
        assert not self.item.has_fail_message()

    @allure.story("过滤条件查询，设置包含条件查询成功")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_select3(self, login_to_item):
        name = self.item.get_find_element_xpath(
            '//div[@class="vxe-table--body-wrapper body--wrapper"]/table[@class="vxe-table--body"]//tr[2]//td[2]'
        ).get_attribute('innerText')
        first_char = name[:1] if name else ""
        self.item.click_button('//div[div[span[text()=" 需求来源编码"]]]//i[contains(@class,"suffixIcon")]')
        self.item.hover("包含")
        sleep(1)
        self.item.select_input('需求来源编码', first_char)
        sleep(1)
        eles = self.item.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        sleep(1)
        list_ = [ele.text for ele in eles]
        self.item.right_refresh('未领料明细')
        assert all(first_char in text for text in list_)
        assert not self.item.has_fail_message()

    @allure.story("过滤条件查询，设置符合开头查询成功")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_select4(self, login_to_item):
        name = self.item.get_find_element_xpath(
            '//div[@class="vxe-table--body-wrapper body--wrapper"]/table[@class="vxe-table--body"]//tr[2]//td[2]'
        ).get_attribute('innerText')
        first_char = name[:1] if name else ""
        self.item.click_button('//div[div[span[text()=" 需求来源编码"]]]//i[contains(@class,"suffixIcon")]')
        self.item.hover("符合开头")
        sleep(1)
        self.item.select_input('需求来源编码', first_char)
        sleep(1)
        eles = self.item.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        sleep(1)
        list_ = [ele.text for ele in eles]
        self.item.right_refresh('未领料明细')
        assert all(str(item).startswith(first_char) for item in list_)
        assert not self.item.has_fail_message()

    @allure.story("过滤条件查询，设置符合结尾查询成功")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_select5(self, login_to_item):
        name = self.item.get_find_element_xpath(
            '//div[@class="vxe-table--body-wrapper body--wrapper"]/table[@class="vxe-table--body"]//tr[2]//td[2]'
        ).get_attribute('innerText')
        last_char = name[-1:] if name else ""
        self.item.click_button('//div[div[span[text()=" 需求来源编码"]]]//i[contains(@class,"suffixIcon")]')
        self.item.hover("符合结尾")
        sleep(1)
        self.item.select_input('需求来源编码', last_char)
        sleep(1)
        eles = self.item.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        sleep(1)
        list_ = [ele.text for ele in eles]
        self.item.right_refresh('未领料明细')
        assert all(str(item).endswith(last_char) for item in list_)
        assert not self.item.has_fail_message()

    @allure.story("清除筛选效果成功")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_clear(self, login_to_item):
        name = "3"
        sleep(1)
        self.item.click_button('//div[div[span[text()=" 需求来源编码"]]]//i[contains(@class,"suffixIcon")]')
        self.item.hover("包含")
        sleep(1)
        self.item.select_input('需求来源编码', name)
        sleep(1)
        self.item.click_button('//div[div[span[text()=" 需求来源编码"]]]//i[contains(@class,"suffixIcon")]')
        self.item.hover("清除所有筛选条件")
        sleep(1)
        ele = self.item.get_find_element_xpath(
            '//div[div[span[text()=" 需求来源编码"]]]//i[contains(@class,"suffixIcon")]').get_attribute(
            "class")
        self.item.right_refresh('未领料明细')
        assert ele == "vxe-icon-funnel suffixIcon"
        assert not self.item.has_fail_message()

    @allure.story("模拟ctrl+i添加重复")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_ctrlIrepeat(self, login_to_item):
        self.item.click_button('//table[@class="vxe-table--body"]//tr[2]//td[2]')
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        message = self.item.get_find_element_xpath('//div[text()=" 记录已存在,请检查！ "]').get_attribute("innerText")
        self.item.click_button('//div[@class="ivu-modal-footer"]//span[text()="关闭"]')
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert message == '记录已存在,请检查！'
        assert not self.item.has_fail_message()

    @allure.story("模拟ctrl+i添加")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_ctrlI(self, login_to_item):
        self.item.click_button('//table[@class="vxe-table--body"]//tr[2]//td[2]')
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
        self.item.click_button('(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]')
        self.item.enter_texts('(//table[@class="vxe-table--body"]//tr[1]/td[4])[2]//input', '1没有数据添加')
        sleep(1)
        ele1 = self.item.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[1]/td[4])[2]//input').get_attribute(
            "value")
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.select_input('父项料号', '1没有数据添加')
        ele2 = self.item.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[4])[1]').get_attribute(
            "innerText")
        assert ele1 == ele2 == '1没有数据添加'
        assert not self.item.has_fail_message()

    @allure.story("模拟ctrl+m修改")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_ctrlM(self, login_to_item):
        self.item.click_button('//table[@class="vxe-table--body"]//tr[1]//td[2]')
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('m').key_up(Keys.CONTROL).perform()
        self.item.click_button('(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]')
        self.item.enter_texts('(//table[@class="vxe-table--body"]//tr[1]/td[4])[2]//input', '1没有数据修改')
        ele1 = self.item.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[1]/td[4])[2]//input').get_attribute(
            "value")
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.select_input('父项料号', '1没有数据修改')
        ele2 = self.item.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[4])[1]').get_attribute(
            "innerText")
        assert ele1 == ele2
        assert not self.item.has_fail_message()

    @allure.story("模拟多选删除")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_shiftdel(self, login_to_item):
        self.item.right_refresh('未领料明细')
        elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]']
        self.item.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = self.item.get_find_element_xpath(elements[1])
        ActionChains(self.driver).key_down(Keys.SHIFT).click(cell2).key_up(Keys.SHIFT).perform()
        sleep(1)
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
        self.item.click_button('(//table[@class="vxe-table--body"]//tr[1]/td[4])[2]')
        self.item.enter_texts('(//table[@class="vxe-table--body"]//tr[1]/td[4])[2]//input', '1没有数据修改1')
        self.item.click_button('(//table[@class="vxe-table--body"]//tr[2]/td[4])[2]')
        self.item.enter_texts('(//table[@class="vxe-table--body"]//tr[2]/td[4])[2]//input', '1没有数据修改12')
        sleep(1)
        ele1 = self.item.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[1]/td[4])[2]').text
        ele2 = self.item.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[2]/td[4])[2]//input').get_attribute("value")
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.select_input('父项料号', '1没有数据修改1')
        ele11 = self.item.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[4])[1]').get_attribute(
            "innerText")
        ele22 = self.item.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[2]/td[4])[1]').get_attribute(
            "innerText")
        assert ele1 == ele11 and ele2 == ele22
        assert not self.item.has_fail_message()
        self.item.select_input('父项料号', '1没有数据修改')
        before_data = self.item.get_find_element_xpath('(//span[contains(text(),"条记录")])[1]').text
        before_count = int(re.search(r'\d+', before_data).group())
        elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[3]//td[1])[2]']
        self.item.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = self.item.get_find_element_xpath(elements[2])
        ActionChains(self.driver).key_down(Keys.SHIFT).click(cell2).key_up(Keys.SHIFT).perform()
        sleep(1)
        self.item.click_del_button()
        self.item.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        message = self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        after_data = self.item.get_find_element_xpath('(//span[contains(text(),"条记录")])[1]').text
        after_count = int(re.search(r'\d+', after_data).group())
        assert message == "删除成功！"
        assert before_count - after_count == 3, f"删除失败: 删除前 {before_count}, 删除后 {after_count}"
        assert not self.item.has_fail_message()

    @allure.story("模拟ctrl+c复制可查询")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_ctrlC(self, login_to_item):
        self.item.right_refresh('未领料明细')
        self.item.click_button('//table[@class="vxe-table--body"]//tr[2]//td[2]')
        before_data = self.item.get_find_element_xpath('//table[@class="vxe-table--body"]//tr[2]//td[2]').text
        sleep(1)
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('c').key_up(Keys.CONTROL).perform()
        self.item.click_button('//div[div[span[text()=" 需求来源编码"]]]//input')
        sleep(1)
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
        eles = self.item.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr[2]//td[2]')
        eles = [ele.text for ele in eles]
        self.item.right_refresh('未领料明细')
        assert all(before_data in ele for ele in eles)
        assert not self.item.has_fail_message()

    @allure.story("模拟Shift+点击可多选ctrl+i添加")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_shift(self, login_to_item):
        elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]']
        self.item.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = self.item.get_find_element_xpath(elements[1])
        ActionChains(self.driver).key_down(Keys.SHIFT).click(cell2).key_up(Keys.SHIFT).perform()
        sleep(1)
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
        num = self.item.finds_elements(By.XPATH, '(//table[@class="vxe-table--body"])[last()]//tr')
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert len(num) == 2
        assert not self.item.has_fail_message()

    @allure.story("模拟Shift+点击可多选ctrl+m编辑")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_ctrls(self, login_to_item):
        elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]']
        self.item.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = self.item.get_find_element_xpath(elements[1])
        ActionChains(self.driver).key_down(Keys.CONTROL).click(cell2).key_up(Keys.CONTROL).perform()
        sleep(1)
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('m').key_up(Keys.CONTROL).perform()
        num = self.item.finds_elements(By.XPATH, '(//table[@class="vxe-table--body"])[last()]//tr')
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        message = self.item.get_find_message()
        assert len(num) == 2 and message == "保存成功"
        assert not self.item.has_fail_message()

    @allure.story("删除数据成功")
    # @pytest.mark.run(order=1)
    def test_unpickedMaterialDetails_delsuccess3(self, login_to_item):
        # 定位内容为‘111’的行
        self.item.wait_for_loading_to_disappear()
        value = ['1测试数据1', '1测试数据2']
        self.item.del_all(value, xpath='//div[div[span[text()=" 需求来源编码"]]]//input')

        self.item.right_refresh('未领料明细')

        sleep(1)
        layout = self.driver.find_elements(By.CLASS_NAME, "tabsDivItem")
        layout_name = "测试布局A"
        if len(layout) > 1:
            self.item.del_layout(layout_name)
        # 定位内容为‘111’的行
        itemdata = [
            self.driver.find_elements(By.XPATH, f'//tr[./td[2][.//span[text()="{v}"]]]/td[2]')
            for v in value[:2]
        ]
        assert all(len(elements) == 0 for elements in itemdata)
        assert not self.item.has_fail_message()
