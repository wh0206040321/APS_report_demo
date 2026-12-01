import logging
import os
from datetime import datetime
from time import sleep

import allure
import pytest
from selenium.webdriver import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import WebDriverException

from Pages.itemsPage.adds_page import AddsPages
from Pages.itemsPage.login_page import LoginPage
from Pages.systemPage.expression_page import ExpressionPage
from Utils.data_driven import DateDriver
from Utils.driver_manager import create_driver, safe_quit, capture_screenshot


@pytest.fixture(scope="module")  # (scope="class")这个参数表示整个测试类共用同一个浏览器，默认一个用例执行一次
def login_to_dictionary():
    driver = None
    try:
        """初始化并返回 driver"""
        date_driver = DateDriver()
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
        list_ = ["系统管理", "系统设置", "字典"]
        for v in list_:
            page.click_button(f'(//span[text()="{v}"])[1]')
        yield driver  # 提供给测试用例使用
    finally:
        if driver:
            safe_quit(driver)


@allure.feature("字典页用例")
@pytest.mark.run(order=219)
class TestSDictionaryPage:

    @allure.story("新增直接点击保存不允许添加")
    # @pytest.mark.run(order=1)
    def test_dictionary_addfail1(self, login_to_dictionary):
        driver = login_to_dictionary  # WebDriver 实例
        dictionary = ExpressionPage(driver)  # 用 driver 初始化 dictionary
        sleep(1)
        dictionary.click_all_button("新增")
        sleep(1)
        dictionary.click_confirm()
        message = dictionary.get_error_message()
        dictionary.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert message == "校验不通过，请检查标红的表单字段！"
        assert not dictionary.has_fail_message()

    @allure.story("新增只填写枚举值点击保存不允许添加")
    # @pytest.mark.run(order=1)
    def test_dictionary_addfail2(self, login_to_dictionary):
        driver = login_to_dictionary  # WebDriver 实例
        dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
        add = AddsPages(driver)
        name = '1字典1'
        xpath_list = [
            '//div[@id="240ciohl-584b"]//input',
            '//div[@id="wsgjozwj-57r6"]//input',
            '//div[@id="0tj1refm-xmig"]//input',
        ]
        dictionary.click_all_button("新增")
        add.batch_modify_input(xpath_list[:1], name)
        dictionary.click_confirm()
        message = dictionary.get_error_message()
        dictionary.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert message == "校验不通过，请检查标红的表单字段！"
        assert not dictionary.has_fail_message()

    @allure.story("添加字典成功")
    # @pytest.mark.run(order=1)
    def test_dictionary_addsuccess1(self, login_to_dictionary):
        driver = login_to_dictionary  # WebDriver 实例
        dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
        add = AddsPages(driver)
        sleep(1)
        name = '1字典1'
        xpath_list = [
            '//div[@id="240ciohl-584b"]//input',
            '//div[@id="wsgjozwj-57r6"]//input',
            '//div[@id="0tj1refm-xmig"]//input',
        ]
        dictionary.click_all_button("新增")
        add.batch_modify_input(xpath_list, name)
        dictionary.click_confirm()
        message = dictionary.get_find_message()
        dictionary.click_button(f'(//div[@id="o6c3f11v-czxj"]//span[text()="{name}"])[1]')
        dictionary.select_input_dictionary(name)
        ele = dictionary.get_find_element_xpath('//table[@class="vxe-table--body"]//tr[1]/td[3]').text
        dictionary.right_refresh('字典')
        assert ele == name
        assert message == "新增成功！"
        assert not dictionary.has_fail_message()

    @allure.story("添加同一个分类枚举值，枚举值不同，添加成功")
    # @pytest.mark.run(order=1)
    def test_dictionary_addsuccess2(self, login_to_dictionary):
        driver = login_to_dictionary  # WebDriver 实例
        dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
        add = AddsPages(driver)
        sleep(1)
        name = '1字典2'
        xpath_list = [
            '//div[@id="240ciohl-584b"]//input',
            '//div[@id="wsgjozwj-57r6"]//input',
            '//div[@id="0tj1refm-xmig"]//input',
        ]
        dictionary.click_all_button("新增")
        add.batch_modify_input(xpath_list[:2], name)
        add.enter_texts(xpath_list[2], '1字典1')
        dictionary.click_confirm()
        message = dictionary.get_find_message()
        dictionary.click_button(f'(//div[@id="o6c3f11v-czxj"]//span[text()="1字典1"])[1]')
        eles = dictionary.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr/td[2]')
        ele = dictionary.get_find_element_xpath(f'//table[@class="vxe-table--body"]//tr/td[4]//span[text()="{name}"]').text
        dictionary.right_refresh('字典')
        assert len(eles) == 2
        assert ele == name
        assert message == "新增成功！"
        assert not dictionary.has_fail_message()

    @allure.story("不允许添加重复枚举值和名称")
    # @pytest.mark.run(order=1)
    def test_dictionary_addrepeat(self, login_to_dictionary):
        driver = login_to_dictionary  # WebDriver 实例
        dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
        add = AddsPages(driver)
        sleep(1)
        name = '1字典1'
        xpath_list = [
            '//div[@id="240ciohl-584b"]//input',
            '//div[@id="wsgjozwj-57r6"]//input',
            '//div[@id="0tj1refm-xmig"]//input',
        ]
        dictionary.click_all_button("新增")
        add.batch_modify_input(xpath_list, name)
        dictionary.click_confirm()
        message = dictionary.get_error_message()
        dictionary.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
        assert message == "列表中已经存在"
        assert not dictionary.has_fail_message()

    @allure.story("编辑枚举值和名称成功")
    # @pytest.mark.run(order=1)
    def test_dictionary_editsuccess1(self, login_to_dictionary):
        driver = login_to_dictionary  # WebDriver 实例
        dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
        sleep(1)
        name = '1字典1'
        dictionary.wait_for_loading_to_disappear()
        dictionary.click_button(f'(//div[@id="o6c3f11v-czxj"]//span[text()="{name}"])[1]')
        dictionary.click_button(f'//table[@class="vxe-table--body"]//tr/td[3]//span[text()="{name}"]')
        dictionary.click_all_button("编辑")
        dictionary.enter_texts('//div[@id="l1ysu7kj-7dnz"]//input', '1字典3')
        dictionary.enter_texts('//div[@id="2wyi3mna-bxi9"]//input', '1字典3')
        dictionary.click_confirm()
        message = dictionary.get_find_message()
        dictionary.click_button(f'(//div[@id="o6c3f11v-czxj"]//span[text()="{name}"])[1]')
        ele1 = dictionary.get_find_element_xpath(f'//table[@class="vxe-table--body"]//tr/td[3]//span[text()="1字典3"]').text
        ele2 = dictionary.get_find_element_xpath(f'//table[@class="vxe-table--body"]//tr/td[4]//span[text()="1字典3"]').text
        dictionary.right_refresh('字典')
        assert message == "编辑成功！"
        assert ele1 == '1字典3' == ele2
        assert not dictionary.has_fail_message()

    @allure.story("编辑分类，列表会增加")
    # @pytest.mark.run(order=1)
    def test_dictionary_editsuccess2(self, login_to_dictionary):
        driver = login_to_dictionary  # WebDriver 实例
        dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
        sleep(1)
        name = '1字典3'
        dictionary.wait_for_loading_to_disappear()
        dictionary.click_button(f'(//div[@id="o6c3f11v-czxj"]//span[text()="1字典1"])[1]')
        dictionary.click_button(f'//table[@class="vxe-table--body"]//tr/td[3]//span[text()="{name}"]')
        dictionary.click_all_button("编辑")
        dictionary.enter_texts('//div[@id="t5rmb5q4-17fw"]//input', '修改分列')
        dictionary.click_confirm()
        message = dictionary.get_find_message()
        sleep(1)
        dictionary.click_button(f'(//div[@id="o6c3f11v-czxj"]//span[text()="修改分列"])[1]')
        ele = dictionary.get_find_element_xpath(
            f'//table[@class="vxe-table--body"]//tr/td[3]//span[text()="{name}"]').text
        dictionary.right_refresh('字典')
        assert message == "编辑成功！"
        assert ele == name
        assert not dictionary.has_fail_message()

    # @allure.story("模拟ctrl+i添加重复")
    # # @pytest.mark.run(order=1)
    # def test_dictionary_ctrlIrepeat(self, login_to_dictionary):
    #     driver = login_to_dictionary  # WebDriver 实例
    #     dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
    #     dictionary.click_button(f'(//div[@id="o6c3f11v-czxj"]//span[text()="1字典1"])[1]')
    #     dictionary.click_button('//table[@class="vxe-table--body"]//tr[1]//td[2]')
    #     ActionChains(driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
    #     ele1 = dictionary.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[3])[2]').get_attribute(
    #         "innerText")
    #     dictionary.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
    #     message = dictionary.get_error_message()
    #     dictionary.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
    #     assert message == '记录已存在,请检查！'
    #     assert not dictionary.has_fail_message()
    #
    # @allure.story("模拟ctrl+i添加")
    # # @pytest.mark.run(order=1)
    # def test_dictionary_ctrlI(self, login_to_dictionary):
    #     driver = login_to_dictionary  # WebDriver 实例
    #     dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
    #     dictionary.click_button('//table[@class="vxe-table--body"]//tr[1]//td[2]')
    #     ActionChains(driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
    #     dictionary.click_button('(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]')
    #     dictionary.enter_texts('(//table[@class="vxe-table--body"]//tr[1]/td[3])[2]//input', '1没有数据添加')
    #     sleep(1)
    #     ele1 = dictionary.get_find_element_xpath(
    #         '(//table[@class="vxe-table--body"]//tr[1]/td[3])[2]//input').get_attribute(
    #         "value")
    #     dictionary.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
    #     dictionary.get_find_message()
    #     dictionary.select_input_language('1没有数据添加')
    #     ele2 = dictionary.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[3])[1]').get_attribute(
    #         "innerText")
    #     assert ele1 == ele2 == '1没有数据添加'
    #     assert not dictionary.has_fail_message()
    #
    # @allure.story("模拟ctrl+m修改")
    # # @pytest.mark.run(order=1)
    # def test_dictionary_ctrlM(self, login_to_dictionary):
    #     driver = login_to_dictionary  # WebDriver 实例
    #     dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
    #     dictionary.click_button('//table[@class="vxe-table--body"]//tr[1]//td[2]')
    #     ActionChains(driver).key_down(Keys.CONTROL).send_keys('m').key_up(Keys.CONTROL).perform()
    #     dictionary.click_button('(//table[@class="vxe-table--body"]//tr[1]/td[2])[2]')
    #     dictionary.enter_texts('(//table[@class="vxe-table--body"]//tr[1]/td[3])[2]//input', '1没有数据修改')
    #     ele1 = dictionary.get_find_element_xpath(
    #         '(//table[@class="vxe-table--body"]//tr[1]/td[3])[2]//input').get_attribute(
    #         "value")
    #     dictionary.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
    #     dictionary.get_find_message()
    #     dictionary.select_input_language('1没有数据修改')
    #     ele2 = dictionary.get_find_element_xpath('(//table[@class="vxe-table--body"]//tr[1]/td[3])[1]').get_attribute(
    #         "innerText")
    #     assert ele1 == ele2
    #     dictionary.click_button('//table[@class="vxe-table--body"]//tr[1]//td[2]')
    #     dictionary.click_all_button('删除')
    #     dictionary.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
    #     message = dictionary.get_find_message()
    #     dictionary.right_refresh('字典')
    #     assert message == "删除成功！"
    #     assert not dictionary.has_fail_message()
    #
    # @allure.story("模拟ctrl+c复制可查询")
    # # @pytest.mark.run(order=1)
    # def test_dictionary_ctrlC(self, login_to_dictionary):
    #     driver = login_to_dictionary  # WebDriver 实例
    #     dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
    #     dictionary.click_button('//table[@class="vxe-table--body"]//tr[2]//td[2]')
    #     before_data = dictionary.get_find_element_xpath('//table[@class="vxe-table--body"]//tr[2]//td[3]').text
    #     sleep(1)
    #     ActionChains(driver).key_down(Keys.CONTROL).send_keys('c').key_up(Keys.CONTROL).perform()
    #     dictionary.click_button('//div[div[span[text()=" 键"]]]//input')
    #     sleep(1)
    #     ActionChains(driver).key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
        sleep(1)
    #     eles = dictionary.finds_elements(By.XPATH, '//table[@class="vxe-table--body"]//tr[2]//td[3]')
    #     eles = [ele.text for ele in eles]
    #     dictionary.right_refresh('字典')
    #     assert all(before_data in ele for ele in eles)
    #     assert not dictionary.has_fail_message()
    #
    # @allure.story("模拟Shift+点击可多选ctrl+i添加")
    # # @pytest.mark.run(order=1)
    # def test_dictionary_shift(self, login_to_dictionary):
    #     driver = login_to_dictionary  # WebDriver 实例
    #     dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
    #     elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
    #                 '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]']
    #     dictionary.click_button(elements[0])
    #     # 第二个单元格 Shift+点击（选择范围）
    #     cell2 = dictionary.get_find_element_xpath(elements[1])
    #     ActionChains(driver).key_down(Keys.SHIFT).click(cell2).key_up(Keys.SHIFT).perform()
    #     sleep(1)
    #     ActionChains(driver).key_down(Keys.CONTROL).send_keys('i').key_up(Keys.CONTROL).perform()
    #     num = dictionary.finds_elements(By.XPATH, '(//table[@class="vxe-table--body"])[last()]//tr')
    #     dictionary.click_button('//div[@class="vxe-modal--footer"]//span[text()="取消"]')
    #     assert len(num) == 2
    #     assert not dictionary.has_fail_message()
    #
    # @allure.story("模拟Shift+点击可多选ctrl+m编辑")
    # # @pytest.mark.run(order=1)
    # def test_dictionary_ctrls(self, login_to_dictionary):
    #     driver = login_to_dictionary  # WebDriver 实例
    #     dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
    #     elements = ['(//table[@class="vxe-table--body"]//tr[1]//td[1])[2]',
    #                 '(//table[@class="vxe-table--body"]//tr[2]//td[1])[2]']
    #     dictionary.click_button(elements[0])
    #     # 第二个单元格 Shift+点击（选择范围）
    #     cell2 = dictionary.get_find_element_xpath(elements[1])
    #     ActionChains(driver).key_down(Keys.CONTROL).click(cell2).key_up(Keys.CONTROL).perform()
    #     sleep(1)
    #     ActionChains(driver).key_down(Keys.CONTROL).send_keys('m').key_up(Keys.CONTROL).perform()
    #     num = dictionary.finds_elements(By.XPATH, '(//table[@class="vxe-table--body"])[last()]//tr')
    #     dictionary.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
    #     message = dictionary.get_find_message()
    #     assert len(num) == 2 and message == "保存成功"
    #     assert not dictionary.has_fail_message()

    @allure.story("删除数据成功")
    # @pytest.mark.run(order=1)
    def test_dictionary_delete(self, login_to_dictionary):
        driver = login_to_dictionary  # WebDriver 实例
        dictionary = ExpressionPage(driver)  # 用 driver 初始化 ExpressionPage
        sleep(1)
        list_name = ['1字典1', '修改分列']
        for name in list_name:
            dictionary.click_button(f'(//div[@id="o6c3f11v-czxj"]//span[text()="{name}"])[1]')
            dictionary.click_button(f'//table[@class="vxe-table--body"]//tr/td[2]')
            dictionary.click_all_button("删除")
            dictionary.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
            message = dictionary.get_find_message()
            assert message == "删除成功！"
        for name in list_name:
            eles = dictionary.finds_elements(By.XPATH, f'(//div[@id="o6c3f11v-czxj"]//span[text()="{name}"])[1]')
            assert len(eles) == 0
        assert not dictionary.has_fail_message()

