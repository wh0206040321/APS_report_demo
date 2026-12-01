import logging
import random
import re
from datetime import date
from time import sleep

import allure
import pytest
from selenium import webdriver
from selenium.common import WebDriverException
from selenium.webdriver import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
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
        page.click_button('(//span[text()="物料库存"])[1]')  # 点击物品
        page.wait_for_loading_to_disappear()
        yield driver  # 提供给测试用例使用
    finally:
        if driver:
            safe_quit(driver)


@allure.feature("物料库存测试用例")
@pytest.mark.run(order=117)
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
            '//div[span[text()=" 物料代码 "]]/following-sibling::div//i',
            '//div[span[text()=" 仓库编码 "]]/following-sibling::div//i',
            '//div[span[text()=" 库位编码 "]]/following-sibling::div//i',
            '//div[span[text()=" 批次号 "]]/following-sibling::div//input',
            '//div[span[text()=" 库存日期 "]]/following-sibling::div//input',
        ]

        # 全部新增输入框xpath
        self.all_input_xpath_list = [
            '//div[span[text()=" 物料代码 "]]/following-sibling::div//input',
            '//div[span[text()=" 仓库编码 "]]/following-sibling::div//input',
            '//div[span[text()=" 库位编码 "]]/following-sibling::div//input',
            '//div[span[text()=" 工厂代码 "]]/following-sibling::div//input',
            '//div[span[text()=" 批次号 "]]/following-sibling::div//input',
            # '//div[span[text()=" 供应商编号 "]]/following-sibling::div//input',
            # '//div[span[text()=" 供应商名称 "]]/following-sibling::div//input',
            '//div[span[text()=" 备注 "]]/following-sibling::div//input',
        ]
        self.all_input_xpath_list += self.custom_xpath_list

        # 全部新增数值输入框xpath
        self.all_num_input_xpath_list = [
            '//div[span[text()=" 库存数量 "]]/following-sibling::div//input',
        ]
        self.all_num_input_xpath_list += self.num_xpath_list1

        # 全部新增日期xpath
        self.all_date_xpath_list = [
            '//div[span[text()=" 库存日期 "]]/following-sibling::div//input',
            '//div[span[text()=" 有效截止日期 "]]/following-sibling::div//input',
        ]
        self.all_date_xpath_list += self.data_xpath_list1

    @allure.story("添加库存信息 不填写数据点击确认 不允许提交")
    # @pytest.mark.run(order=1)
    def test_materialInventory_addfail(self, login_to_item):
        # divs = self.driver.find_elements(By.CLASS_NAME, "tabsDivItem")
        # find_layout = self.driver.find_elements(By.XPATH, '//div[text()=" 测试布局A "]')
        # if len(find_layout) == 0 and len(divs) > 1:
        #     layout = "测试布局A"
        #     self.item.add_layout(layout)
        self.item.click_add_button()
        # 在途库存单据号xpath
        input_box = self.item.get_find_element_xpath(
            "//div[@id='p34nag46-7evf']//input"
        )
        # 在途数量xpath
        inputname_box = self.item.get_find_element_xpath(
            "//div[@id='ywz9q11i-sp3b']//input"
        )

        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        # 断言边框颜色是否为红色（可以根据实际RGB值调整）
        sleep(1)
        border_color = input_box.value_of_css_property("border-color")
        bordername_color = inputname_box.value_of_css_property("border-color")
        expected_color = "rgb(255, 0, 0)"  # 红色的 rgb 值
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert (
            border_color == expected_color
        ), f"预期边框颜色为{expected_color}, 但得到{border_color}"
        assert (
            bordername_color == expected_color
        ), f"预期边框颜色为{expected_color}, 但得到{bordername_color}"
        # assert layout == name
        assert not self.item.has_fail_message()

    @allure.story("添加物料库存信息，只填写物料代码，不填写仓库代码等，不允许提交")
    # @pytest.mark.run(order=2)
    def test_materialInventory_addcodefail(self, login_to_item):

        self.item.click_add_button()
        self.item.enter_texts(
            "//div[@id='p34nag46-7evf']//input", "text1231"
        )
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        input_box = self.item.get_find_element_xpath(
            "//div[@id='ywz9q11i-sp3b']//input"
        )
        # 断言边框颜色是否为红色（可以根据实际RGB值调整）
        sleep(1)
        border_color = input_box.value_of_css_property("border-color")
        expected_color = "rgb(255, 0, 0)"  # 红色的 rgb 值
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert (
            border_color == expected_color
        ), f"预期边框颜色为{expected_color}, 但得到{border_color}"
        assert not self.item.has_fail_message()

    @allure.story("添加数据成功")
    # @pytest.mark.run(order=1)
    def test_materialInventory_addsuccess(self, login_to_item):

        text_str = "1测试数据A"
        date_str = "2025/07/23 00:00:00"
        self.item.click_add_button()  # 检查点击添加
        sleep(1)
        self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[:3], '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
        self.item.batch_modify_inputs([self.req_input_xpath_list[3]], text_str)
        self.item.batch_modify_inputs(self.req_input_xpath_list[-1:], date_str)
        self.item.batch_modify_inputs(self.all_num_input_xpath_list, '100')

        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        ele = self.item.finds_elements(By.XPATH,
                                       f'//table[@class="vxe-table--body"]//tr/td[7]//span[text()="{text_str}"]')
        assert len(ele) == 1
        assert not self.item.has_fail_message()

    @allure.story("添加数据重复")
    # @pytest.mark.run(order=1)
    def test_materialInventory_addrepeat(self, login_to_item):

        text_str = "1测试数据A"
        date_str = "2025/07/23 00:00:00"
        self.item.click_add_button()  # 检查点击添加
        sleep(1)
        self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[:3],
                                           '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
        self.item.batch_modify_inputs([self.req_input_xpath_list[3]], text_str)
        self.item.batch_modify_inputs(self.req_input_xpath_list[-1:], date_str)
        self.item.batch_modify_inputs(self.all_num_input_xpath_list, '100')

        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sleep(1)
        # 获取重复弹窗文字
        error_popup = self.item.finds_elements(By.XPATH,'//div[text()=" 记录已存在,请检查！ "]')
        self.item.click_button('//button[@type="button"]/span[text()="关闭"]')
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert (
            len(error_popup) == 1
        ), f"预期数据是记录已存在,请检查，实际得到{error_popup}"
        assert not self.item.has_fail_message()

    @allure.story("取消删除数据")
    # @pytest.mark.run(order=1)
    def test_materialInventory_delcancel(self, login_to_item):
        sleep(1)
        text_str = "1测试数据A"
        # 定位内容为‘111’的行
        self.item.click_button(f'//tr[./td[7][.//span[text()="{text_str}"]]]/td[2]')
        self.item.click_del_button()  # 点击删除
        sleep(1)
        # 点击取消
        self.item.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="取消"]')
        sleep(1)
        # 定位内容为‘111’的行
        itemdata = self.item.get_find_element_xpath(
            f'//tr[./td[7][.//span[text()="{text_str}"]]]/td[7]'
        ).text
        assert itemdata == text_str, f"预期{itemdata}"
        assert not self.item.has_fail_message()

    @allure.story("添加测试数据")
    # @pytest.mark.run(order=1)
    def test_materialInventory_addsuccess1(self, login_to_item):

        text_str = "1测试数据BB"
        date_str = "2025/07/23 00:00:00"
        self.item.click_add_button()  # 检查点击添加
        sleep(1)
        self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[:3],
                                           '(//table[@class="vxe-table--body"]//tr[2]/td[2])[last()]')
        self.item.batch_modify_inputs([self.req_input_xpath_list[3]], text_str)
        self.item.batch_modify_inputs(self.req_input_xpath_list[-1:], date_str)
        self.item.batch_modify_inputs(self.all_num_input_xpath_list, '100')

        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        ele = self.item.finds_elements(By.XPATH,
                                       f'//table[@class="vxe-table--body"]//tr/td[7]//span[text()="{text_str}"]')
        assert len(ele) == 1
        assert not self.item.has_fail_message()

    @allure.story("添加测试数据成功")
    # @pytest.mark.run(order=1)
    def test_materialInventory_addtest(self, login_to_item):
        test_data = ["批次号数据A", "批次号数据B"]
        date_str = "2025/07/23 00:00:00"
        for supplier_code in test_data:
            self.item.select_input('批次号', supplier_code)
            # 检查数据是否已经存在
            rows = self.item.finds_elements(
                By.XPATH,
                f'//tr[./td[7][.//span[text()="{supplier_code}"]]]/td[7]'
            )
            # 不存在才新增
            if len(rows) == 0:
                self.item.click_add_button()
                sleep(1)
                self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[:3],
                                                   '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
                self.item.batch_modify_inputs([self.req_input_xpath_list[3]], supplier_code)
                self.item.batch_modify_inputs(self.req_input_xpath_list[-1:], date_str)
                self.item.batch_modify_inputs(self.all_num_input_xpath_list, '100')

                self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
                self.item.get_find_message()
                self.item.wait_for_loading_to_disappear()
                ele = self.item.finds_elements(By.XPATH,
                                               f'//table[@class="vxe-table--body"]//tr/td[7]//span[text()="{supplier_code}"]')
                assert len(ele) == 1

        # 检查页面是否出现失败提示
        assert not self.item.has_fail_message()

    @allure.story("修改成功")
    # @pytest.mark.run(order=1)
    def test_materialInventory_editcodesuccess(self, login_to_item):
        text_str = "1测试数据B"
        self.item.select_input('批次号', text_str)
        # 选中1测试A物料代码
        self.item.click_button(f'//tr[./td[7][.//span[text()="1测试数据BB"]]]/td[2]')
        # 点击修改按钮
        self.item.click_edi_button()
        sleep(1)

        self.item.batch_modify_inputs([self.req_input_xpath_list[3]], text_str)
        before_values = self.item.batch_acquisition_inputs(self.req_input_xpath_list)
        # 点击确定
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        # 选中刚刚编辑的数据
        self.item.click_button(f'//tr[./td[7][.//span[text()="{text_str}"]]]/td[2]')
        # 点击编辑按钮
        self.item.click_edi_button()
        sleep(1)
        after_values = self.item.batch_acquisition_inputs(self.req_input_xpath_list)
        sleep(1)
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert before_values == after_values
        assert not self.item.has_fail_message()

    @allure.story("修改物料员代码重复")
    # @pytest.mark.run(order=1)
    def test_materialInventory_editrepeat(self, login_to_item):
        self.item.right_refresh('物料库存')

        # 选中1测试A工厂代码
        self.item.click_button('//tr[./td[7][.//span[text()="1测试数据A"]]]/td[2]')
        # 点击修改按钮
        self.item.click_edi_button()
        self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[:3],
                                           '(//table[@class="vxe-table--body"]//tr[2]/td[2])[last()]')
        self.item.batch_modify_inputs([self.req_input_xpath_list[3]], '1测试数据B')
        # 点击确定
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sleep(2)
        # 获取重复弹窗文字
        error_popup = self.item.finds_elements(By.XPATH,
            '//div[text()=" 记录已存在,请检查！ "]'
        )
        self.item.click_button('//button[@type="button"]/span[text()="关闭"]')
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert len(error_popup) == 1, f"预期数据{error_popup}"
        assert not self.item.has_fail_message()

    @allure.story("删除数据成功")
    # @pytest.mark.run(order=1)
    def test_materialInventory_delsuccess1(self, login_to_item):
        text_str = "1测试数据B"
        # self.driver.refresh()
        self.item.wait_for_loading_to_disappear()
        # 定位内容为‘111’的行
        self.item.click_button(f'//tr[./td[7][.//span[text()="{text_str}"]]]/td[2]')
        self.item.click_del_button()  # 点击删除
        sleep(1)
        # 点击确定
        # 找到共同的父元素
        self.item.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        self.item.click_ref_button()
        sleep(1)
        # 定位内容为‘111’的行
        itemdata = self.driver.find_elements(
            By.XPATH, f'//tr[./td[7][.//span[text()="{text_str}"]]]/td[2]'
        )
        assert len(itemdata) == 0
        assert not self.item.has_fail_message()

    @allure.story("编辑全部选项成功")
    # @pytest.mark.run(order=1)
    def test_materialInventory_editnamesuccess(self, login_to_item):
        # 输入框要修改的值
        input_value = '11测试全部数据'
        text_str = "111"
        date_str = "2025/07/23 00:00:00"
        sleep(1)
        # 选中编辑数据
        self.item.click_button('//tr[./td[7][.//span[text()="1测试数据A"]]]/td[2]')
        # 点击修改按钮
        self.item.click_edi_button()
        self.item.batch_modify_inputs(self.all_input_xpath_list, input_value)
        self.item.batch_modify_inputs(self.all_date_xpath_list, date_str)
        self.item.batch_modify_inputs(self.all_num_input_xpath_list, text_str)

        all_value = self.all_input_xpath_list + self.all_date_xpath_list + self.all_num_input_xpath_list
        len_num = len(all_value)
        before_all_value = self.item.batch_acquisition_inputs(all_value)
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        self.item.right_refresh('物料库存')
        self.item.wait_for_loading_to_disappear()
        num = self.item.go_settings_page()
        sleep(1)
        self.item.select_input('物料代码', input_value)
        sleep(1)
        self.item.click_button(
            f'(//div[@class="vxe-table--main-wrapper"])[2]//table[@class="vxe-table--body"]//tr/td[2][.//span[text()="{input_value}"]]')
        sleep(1)
        self.item.click_edi_button()
        after_all_value = self.item.batch_acquisition_inputs(all_value)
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
            self.item.right_refresh('物料库存')
        assert before_all_value == after_all_value and username == DateDriver().username and today_str in updatatime and int(
            num) == (int(len_num) + 3)
        assert all(before_all_value), "列表中存在为空或为假值的元素！"

    @allure.story("刷新成功")
    # @pytest.mark.run(order=1)
    def test_materialInventory_refreshsuccess(self, login_to_item):

        filter_results = self.item.filter_method('//span[text()=" 物料代码"]/ancestor::div[3]//span//span//span')
        print('filter_results', filter_results)
        assert filter_results
        assert not self.item.has_fail_message()

    @allure.story("新增全部数据测试")
    # @pytest.mark.run(order=1)
    def test_materialInventory_add_success(self, login_to_item):
        input_value = '11测试全部数据'
        text_str = "111"
        date_str = "2025/07/17 00:00:00"
        sleep(1)
        self.item.click_add_button()  # 点击添加
        self.item.batch_modify_inputs(self.all_input_xpath_list, input_value)
        self.item.batch_modify_inputs(self.all_date_xpath_list, date_str)
        self.item.batch_modify_inputs(self.all_num_input_xpath_list, text_str)

        all_value = self.all_input_xpath_list + self.all_date_xpath_list + self.all_num_input_xpath_list
        len_num = len(all_value)
        before_all_value = self.item.batch_acquisition_inputs(all_value)
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        self.item.right_refresh('物料库存')
        self.item.wait_for_loading_to_disappear()
        num = self.item.go_settings_page()
        sleep(1)
        self.item.select_input('物料代码', input_value)
        sleep(1)
        self.item.click_button(
            f'(//div[@class="vxe-table--main-wrapper"])[2]//table[@class="vxe-table--body"]//tr/td[2][.//span[text()="{input_value}"]]')
        sleep(1)
        self.item.click_edi_button()
        after_all_value = self.item.batch_acquisition_inputs(all_value)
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
            self.item.right_refresh('物料库存')
        assert before_all_value == after_all_value and username == DateDriver().username and today_str in updatatime and int(
            num) == (int(len_num) + 3)
        assert all(before_all_value), "列表中存在为空或为假值的元素！"
        assert not self.item.has_fail_message()

    @allure.story("新增多条数据")
    # @pytest.mark.run(order=1)
    def test_materialInventory_adds(self, login_to_item):
        # 输入框要修改的值
        text_str = "1测试数据1"
        date_str = "2025/07/25 00:00:00"
        sleep(1)
        self.item.click_add_button()  # 检查点击添加
        sleep(1)
        self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[:3],
                                           '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
        self.item.batch_modify_inputs([self.req_input_xpath_list[3]], text_str)
        self.item.batch_modify_inputs(self.req_input_xpath_list[-1:], date_str)
        self.item.batch_modify_inputs(self.all_num_input_xpath_list, '100')

        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        ele = self.item.finds_elements(By.XPATH,
                                       f'//table[@class="vxe-table--body"]//tr/td[7]//span[text()="{text_str}"]')
        assert len(ele) == 1
        sleep(2)
        # 输入框要修改的值
        text_str = "1测试数据2"
        date_str = "2025/07/23 00:00:00"
        sleep(1)
        self.item.click_add_button()  # 检查点击添加
        sleep(1)
        self.item.batch_modify_dialog_boxs(self.req_input_xpath_list[:3],
                                           '(//table[@class="vxe-table--body"]//tr[2]/td[2])[last()]')
        self.item.batch_modify_inputs([self.req_input_xpath_list[3]], text_str)
        self.item.batch_modify_inputs(self.req_input_xpath_list[-1:], date_str)
        self.item.batch_modify_inputs(self.all_num_input_xpath_list, '100')

        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        ele = self.item.finds_elements(By.XPATH,
                                       f'//table[@class="vxe-table--body"]//tr/td[7]//span[text()="{text_str}"]')
        assert len(ele) == 1
        assert not self.item.has_fail_message()

    @allure.story("查询物料代码成功")
    # @pytest.mark.run(order=1)
    def test_materialInventory_selectcodesuccess(self, login_to_item):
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
        item.click_button('//div[text()="物料代码" and contains(@optid,"opt_")]')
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
    def test_materialInventory_selectnodatasuccess(self, login_to_item):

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
        # 点击物料代码
        self.item.click_button('//div[text()="物料代码" and contains(@optid,"opt_")]')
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
        self.item.click_ref_button()
        assert len(itemcode) == 0
        assert not self.item.has_fail_message()

    @allure.story("过滤条件查询，一个不选，显示正常")
    # @pytest.mark.run(order=1)
    def test_materialInventory_select2(self, login_to_item):
        self.item.click_button('//div[div[span[text()=" 物料代码"]]]//i[contains(@class,"suffixIcon")]')
        sleep(1)
        eles = self.item.get_find_element_xpath(
            '(//div[@class="vxe-pulldown--panel-wrapper"])//label/span').get_attribute(
            "class")
        if eles == "ivu-checkbox ivu-checkbox-checked":
            self.item.click_button('(//div[@class="vxe-pulldown--panel-wrapper"])//label/span')
            self.item.click_button('//div[@class="filter-btn-bar"]/button')
        sleep(1)
        self.item.click_button('//div[div[span[text()=" 物料代码"]]]//input')
        eles = self.item.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        self.item.right_refresh('物料库存')
        assert len(eles) == 0
        assert not self.item.has_fail_message()

    @allure.story("过滤条件查询，设置包含条件查询成功")
    # @pytest.mark.run(order=1)
    def test_materialInventory_select3(self, login_to_item):
        name = self.item.get_find_element_xpath(
            '//div[@class="vxe-table--body-wrapper body--wrapper"]/table[@class="vxe-table--body"]//tr[2]//td[2]'
        ).get_attribute('innerText')
        first_char = name[:1] if name else ""
        self.item.click_button('//div[div[span[text()=" 物料代码"]]]//i[contains(@class,"suffixIcon")]')
        self.item.hover("包含")
        sleep(1)
        self.item.select_input('物料代码', first_char)
        sleep(1)
        eles = self.item.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        sleep(1)
        list_ = [ele.text for ele in eles]
        self.item.right_refresh('物料库存')
        assert all(first_char in text for text in list_)
        assert not self.item.has_fail_message()

    @allure.story("过滤条件查询，设置符合开头查询成功")
    # @pytest.mark.run(order=1)
    def test_materialInventory_select4(self, login_to_item):
        name = self.item.get_find_element_xpath(
            '//div[@class="vxe-table--body-wrapper body--wrapper"]/table[@class="vxe-table--body"]//tr[2]//td[2]'
        ).get_attribute('innerText')
        first_char = name[:1] if name else ""
        self.item.click_button('//div[div[span[text()=" 物料代码"]]]//i[contains(@class,"suffixIcon")]')
        self.item.hover("符合开头")
        sleep(1)
        self.item.select_input('物料代码', first_char)
        sleep(1)
        eles = self.item.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        sleep(1)
        list_ = [ele.text for ele in eles]
        self.item.right_refresh('物料库存')
        assert all(str(item).startswith(first_char) for item in list_)
        assert not self.item.has_fail_message()

    @allure.story("过滤条件查询，设置符合结尾查询成功")
    # @pytest.mark.run(order=1)
    def test_materialInventory_select5(self, login_to_item):
        name = self.item.get_find_element_xpath(
            '//div[@class="vxe-table--body-wrapper body--wrapper"]/table[@class="vxe-table--body"]//tr[2]//td[2]'
        ).get_attribute('innerText')
        last_char = name[-1:] if name else ""
        self.item.click_button('//div[div[span[text()=" 物料代码"]]]//i[contains(@class,"suffixIcon")]')
        self.item.hover("符合结尾")
        sleep(1)
        self.item.select_input('物料代码', last_char)
        sleep(1)
        eles = self.item.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr//td[2]')
        sleep(1)
        list_ = [ele.text for ele in eles]
        self.item.right_refresh('物料库存')
        assert all(str(item).endswith(last_char) for item in list_)
        assert not self.item.has_fail_message()

    @allure.story("清除筛选效果成功")
    # @pytest.mark.run(order=1)
    def test_materialInventory_clear(self, login_to_item):
        name = "3"
        sleep(1)
        self.item.click_button('//div[div[span[text()=" 物料代码"]]]//i[contains(@class,"suffixIcon")]')
        self.item.hover("包含")
        sleep(1)
        self.item.select_input('物料代码', name)
        sleep(1)
        self.item.click_button('//div[div[span[text()=" 物料代码"]]]//i[contains(@class,"suffixIcon")]')
        self.item.hover("清除所有筛选条件")
        sleep(1)
        ele = self.item.get_find_element_xpath(
            '//div[div[span[text()=" 物料代码"]]]//i[contains(@class,"suffixIcon")]').get_attribute(
            "class")
        self.item.right_refresh('物料库存')
        assert ele == "vxe-icon-funnel suffixIcon"
        assert not self.item.has_fail_message()

    @allure.story("模拟ctrl+i添加重复")
    # @pytest.mark.run(order=1)
    def test_materialInventory_ctrlIrepeat(self, login_to_item):
        self.item.click_button('//table[@class="vxe-table--body"]//tr[2]//td[2]')
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
        ele1 = self.item.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]').get_attribute(
            "innerText")
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        message = self.item.get_find_element_xpath('//div[text()=" 记录已存在,请检查！ "]').get_attribute("innerText")
        self.item.click_button('//div[@class="ivu-modal-footer"]//span[text()="关闭"]')
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert message == '记录已存在,请检查！'
        assert not self.item.has_fail_message()

    @allure.story("模拟ctrl+i添加")
    # @pytest.mark.run(order=1)
    def test_materialInventory_ctrlI(self, login_to_item):
        self.item.click_button('//table[@class="vxe-table--body"]//tr[2]//td[2]')
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
        self.item.click_button('(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
        self.item.enter_texts('(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]//input', '1没有数据添加')
        sleep(1)
        ele1 = self.item.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]//input').get_attribute(
            "value")
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.select_input('物料代码', '1没有数据添加')
        ele2 = self.item.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[2])[1]').get_attribute(
            "innerText")
        assert ele1 == ele2 == '1没有数据添加'
        assert not self.item.has_fail_message()

    @allure.story("模拟ctrl+m修改")
    # @pytest.mark.run(order=1)
    def test_materialInventory_ctrlM(self, login_to_item):
        self.item.click_button('//table[@class="vxe-table--body"]//tr[1]//td[2]')
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('m').key_up(Keys.CONTROL).perform()
        self.item.click_button('(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
        self.item.enter_texts('(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]//input', '1没有数据修改')
        ele1 = self.item.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]//input').get_attribute(
            "value")
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.select_input('物料代码', '1没有数据修改')
        ele2 = self.item.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[2])[1]').get_attribute(
            "innerText")
        assert ele1 == ele2
        assert not self.item.has_fail_message()

    @allure.story("模拟多选删除")
    # @pytest.mark.run(order=1)
    def test_materialInventory_shiftdel(self, login_to_item):
        self.item.right_refresh('物料库存')
        elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]']
        self.item.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = self.item.get_find_element_xpath(elements[1])
        ActionChains(self.driver).key_down(Keys.SHIFT).click(cell2).key_up(Keys.SHIFT).perform()
        sleep(1)
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
        self.item.click_button('(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]')
        self.item.enter_texts('(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]//input', '1没有数据修改1')
        self.item.click_button('(//table[@class="vxe-table--body"]//tr[2]/td[2])[last()]')
        self.item.enter_texts('(//table[@class="vxe-table--body"]//tr[2]/td[2])[last()]//input', '1没有数据修改12')
        sleep(1)
        ele1 = self.item.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[1]/td[2])[last()]').text
        ele2 = self.item.get_find_element_xpath(
            '(//table[@class="vxe-table--body"]//tr[2]/td[2])[last()]//input').get_attribute("value")
        self.item.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        self.item.get_find_message()
        self.item.select_input('物料代码', '1没有数据修改1')
        ele11 = self.item.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[2])[1]').get_attribute(
            "innerText")
        ele22 = self.item.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[2]/td[2])[1]').get_attribute(
            "innerText")
        assert ele1 == ele11 and ele2 == ele22
        assert not self.item.has_fail_message()
        self.item.select_input('物料代码', '1没有数据修改')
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
    def test_materialInventory_ctrlC(self, login_to_item):
        self.item.right_refresh('物料库存')
        self.item.click_button('//table[@class="vxe-table--body"]//tr[2]//td[2]')
        before_data = self.item.get_find_element_xpath('//table[@class="vxe-table--body"]//tr[2]//td[2]').text
        sleep(1)
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('c').key_up(Keys.CONTROL).perform()
        self.item.click_button('//div[div[span[text()=" 物料代码"]]]//input')
        sleep(1)
        ActionChains(self.driver).key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
        eles = self.item.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr[2]//td[2]')
        eles = [ele.text for ele in eles]
        self.item.right_refresh('物料库存')
        assert all(before_data in ele for ele in eles)
        assert not self.item.has_fail_message()

    @allure.story("模拟Shift+点击可多选ctrl+i添加")
    # @pytest.mark.run(order=1)
    def test_materialInventory_shift(self, login_to_item):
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
    def test_materialInventory_ctrls(self, login_to_item):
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
    def test_materialInventory_delsuccess3(self, login_to_item):
        # 定位内容为‘111’的行
        self.item.wait_for_loading_to_disappear()
        self.item.select_input('批次号', '1测试数据')
        before_data = self.item.get_find_element_xpath('(//span[contains(text(),"条记录")])[1]').text
        before_count = int(re.search(r'\d+', before_data).group())
        elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
                    '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]']
        self.item.click_button(elements[0])
        # 第二个单元格 Shift+点击（选择范围）
        cell2 = self.item.get_find_element_xpath(elements[1])
        ActionChains(self.driver).key_down(Keys.SHIFT).click(cell2).key_up(Keys.SHIFT).perform()
        sleep(1)
        self.item.click_del_button()
        self.item.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
        message = self.item.get_find_message()
        self.item.wait_for_loading_to_disappear()
        after_data = self.item.get_find_element_xpath('(//span[contains(text(),"条记录")])[1]').text
        after_count = int(re.search(r'\d+', after_data).group())
        assert message == "删除成功！"
        assert before_count - after_count == 2, f"删除失败: 删除前 {before_count}, 删除后 {after_count}"
        sleep(1)
        layout = self.driver.find_elements(By.CLASS_NAME, "tabsDivItem")
        layout_name = "测试布局A"
        if len(layout) > 1:
            self.item.del_layout(layout_name)
        assert not self.item.has_fail_message()

    # def test_demo(self, login_to_item):
    #     # 获取所有button子元素
    #     sleep(5)
    #     layout = self.driver.find_elements(By.CLASS_NAME, "tabsDivItem")
    #     print('layout',len(layout))
    #     input()
