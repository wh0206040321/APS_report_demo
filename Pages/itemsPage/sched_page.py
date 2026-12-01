from time import sleep

from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver import Keys, ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from Pages.base_page import BasePage


class SchedPage(BasePage):
    def __init__(self, driver):
        super().__init__(driver)  # 调用基类构造函数

    def click_add_schedbutton(self):
        """点击添加方案按钮."""
        self.click_button('//span[text()="新增方案"]')
        sleep(1)

    def click_del_schedbutton(self):
        """点击删除方案按钮."""
        self.click_button('//span[text()="删除方案"]')

    def click_add_commandbutton(self):
        """点击添加命令按钮."""
        self.click_button('//i[@class="ivu-icon ivu-icon-md-add"]')

    def click_del_commandbutton(self):
        """点击删除命令按钮."""
        self.click_button('//i[@class="ivu-icon ivu-icon-md-close"]')

    def click_up_commandbutton(self):
        """点击向上移动命令按钮."""
        self.click_button('//i[@class="ivu-icon ivu-icon-md-arrow-up"]')

    def click_down_commandbutton(self):
        """点击向下移动命令按钮."""
        self.click_button('//i[@class="ivu-icon ivu-icon-md-arrow-down"]')

    def click_attribute_button(self):
        """点击属性设置按钮."""
        sleep(1)
        self.click_button('//span[text()="属性设置"]')

    def click_sched_button(self):
        """点击均衡排产按钮."""
        self.click_button('//div[text()=" 分派属性 "]')

    def click_time_sched(self):
        """点击时间属性"""
        self.click_button('//div[text()=" 时间属性 "]')

    def click_general_sched(self):
        """点击时间属性"""
        self.click_button('//div[text()=" 通用属性 "]')

    def click_name_ok(self):
        """点击确定按钮."""
        sleep(1)
        self.click_button('//div[@class="vxe-modal--footer"]//span[text()="确定"]')
        sleep(1)

    def click_ok_schedbutton(self):
        """点击确定按钮."""
        sleep(1)
        self.click_button('//div[@class="ivu-modal-confirm"]//span[text()="确定"]')
        sleep(1)

    def click_ok_button(self):
        """点击确定按钮."""
        self.click_button('(//button[@class="ivu-btn ivu-btn-primary"])[3]')

    def click_save_button(self):
        """点击保存按钮."""
        self.click_button('//button[./span[text()="保存设置"]]')
        self.get_find_message()
        sleep(1)

    def enter_texts(self, xpath, text):
        """输入文字."""
        self.enter_text(By.XPATH, xpath, text)

    def click_button(self, xpath):
        """点击按钮."""
        self.click(By.XPATH, xpath)

    def get_find_element_xpath(self, xpath):
        """获取用户头像元素，返回该元素。如果元素未找到，返回None。"""
        try:
            return self.find_element(By.XPATH, xpath)
        except NoSuchElementException:
            return None

    def get_find_elements_xpath(self, xpath):
        """获取用户头像元素，返回该元素。如果元素未找到，返回None。"""
        self.finds_elements(By.XPATH, xpath)

    def get_find_element_class(self, classname):
        """获取用户头像元素，返回该元素。如果元素未找到，返回None。"""
        try:
            return self.find_element(By.CLASS_NAME, classname)
        except NoSuchElementException:
            return None

    def right_refresh(self, name):
        """右键刷新."""
        self.click_button('(//div[@class="vxe-modal--footer"]//span[text()="取消"])[1]')
        sleep(0.5)
        but = self.get_find_element_xpath(f'//div[@class="scroll-body"]/div[.//div[text()=" {name} "]]')
        but.click()
        # 右键点击
        ActionChains(self.driver).context_click(but).perform()
        self.click_button('//li[text()=" 刷新"]')
        self.wait_for_el_loading_mask()
        sleep(1)

    def right_refresh_1(self, name):
        """右键刷新."""
        but = self.get_find_element_xpath(f'//div[@class="scroll-body"]/div[.//div[text()=" {name} "]]')
        but.click()
        # 右键点击
        ActionChains(self.driver).context_click(but).perform()
        self.click_button('//li[text()=" 刷新"]')
        self.wait_for_el_loading_mask()

    def get_find_message(self):
        """获取错误信息"""
        message = WebDriverWait(self.driver, 10).until(
            EC.visibility_of_element_located(
                (By.XPATH, '//div[@class="el-message el-message--success"]/p')
            )
        )
        return message.text

    def get_error_message(self):
        """获取错误信息"""
        message = WebDriverWait(self.driver, 10).until(
            EC.visibility_of_element_located(
                (By.XPATH, '//div[@class="el-message el-message--error"]/p')
            )
        )
        return message.text

    def get_error_messagetext(self):
        """获取错误信息"""
        message = self.get_find_element_xpath('//div[@class="ivu-form-item-error-tip"]')
        return message.text

    def wait_for_el_loading_mask(self, timeout=15):
        WebDriverWait(self.driver, timeout).until(
            EC.invisibility_of_element_located((By.CLASS_NAME, "el-loading-mask"))
        )
        sleep(1)

    def get_after_value(self, name):
        """获取保存之后的值"""
        self.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[1]')
        self.click_save_button()
        self.driver.refresh()
        sleep(1)
        self.click_button(f'//ul[@visible="visible"]//ul//span[text()="{name}"]')
        self.click_attribute_button()

    def add_copy_sched(self, name=[]):
        """添加复制方案"""
        for v in name:
            self.click_add_schedbutton()
            self.enter_texts('//label[text()="名称"]/following-sibling::div//input', v)
            self.click_button('//div[label[text()="创建方式"]]//label[text()="复制方案"]')
            self.click_button(
                '//label[text()="选择复制的方案"]/following-sibling::div/div'
            )  # 点击下拉框
            sleep(1)
            self.click_button('//div[@data-transfer="true"]/ul[@class="ivu-select-dropdown-list"]/li[1]')
            self.click_name_ok()  # 点击确定
            self.click_save_button()  # 点击保存

    def add_copy_materialsched(self, name=[]):
        """添加复制方案"""
        ele = self.get_find_element_xpath(
            '//div[@class="h-69 background-ffffff"]//label[1]'
        ).text
        for v in name:
            self.click_add_schedbutton()
            self.enter_texts('//label[text()="名称"]/following-sibling::div//input', v)
            self.click_button('//div[label[text()="创建方式"]]//label[text()="复制方案"]')
            self.click_button(
                '//label[text()="选择复制的方案"]/following-sibling::div/div'
            )  # 点击下拉框
            sleep(1)
            self.click_button(f'//li[text()="{ele}"]')
            self.click_name_ok()  # 点击确定
            self.click_save_button()  # 点击保存

    def del_all_sched(self, name=[]):
        """删除所有方案"""
        for v in name:
            self.click_button(f'//label[text()="{v}"]')
            self.click_del_schedbutton()  # 点击删除
            self.click_button('//div[@class="ivu-modal-confirm-footer"]//span[text()="确定"]')
            # 点击保存
            self.click_save_button()

    def select_menu_options(self, menu_names: list, index: int = 2):
        """批量选择菜单选项"""
        for name in menu_names:
            xpaths = [
                f'//div[span[text()="{name}"]]/following-sibling::div',
                f'//div[span[text()="{name}"]]/following-sibling::div//ul[2]/li[{index}]'
            ]

            for xpath in xpaths:
                self.click_button(xpath)
                sleep(0.5)

    def get_input_values(self, menu_names: list) -> list:
        """根据菜单名称批量获取对应输入框的 value"""
        return [
            self.get_find_element_xpath(
                f'//div[span[text()="{name}"]]/following-sibling::div//input/following-sibling::div/input'
            ).get_attribute("value")
            for name in menu_names
        ]

    def batch_sched_dialog_box(self, xpath_list=[], new_value=""):
        """选择对话框选择表格"""
        for index, xpath in enumerate(xpath_list, start=1):
            try:
                self.click_button(xpath)
                sleep(3)
                ele = self.get_find_element_xpath(f'(//table[@class="vxe-table--body"]//tr[1]/td[2]/div/span)[1]').get_attribute('class')
                if 'is--checked'not in ele:
                    self.click_button(f'(//table[@class="vxe-table--body"]//tr[1]/td[2]/div/span)[1]')
                try:
                    self.click_button(f'(//div[@class="vxe-modal--footer"]//span[text()="确定"])[last()]')
                except Exception as e:
                    self.click_button(f'(//div[@class="vxe-modal--footer"]//span[text()="确定"])[3]')
            except NoSuchElementException:
                print(f"未找到元素: {xpath}")
            except Exception as e:
                print(f"操作 {xpath} 时出错: {str(e)}")

    def click_property_editing(self, name):
        self.click_button(
            f'//div[span[text()="{name}"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        self.click_button('//div[text()="表达式列表"]/ancestor::div[@class="vxe-modal--box"]//i[@class="ivu-icon ivu-icon-md-add"]')
        self.click_button('(//i[@class="ivu-icon ivu-icon-md-albums"])[last()]')
        sleep(2)
        ele = self.get_find_element_xpath(
            '//span[text()="绝对值函数"]'
        )
        # 双击命令
        ActionChains(self.driver).double_click(ele).perform()
        sleep(1)
        self.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[3]')
        self.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[2]')
        sleep(1)

    def del_property_editing(self, name):
        self.click_button(
            f'//div[span[text()="{name}"]]/following-sibling::div//i[@class="ivu-icon ivu-icon-md-albums"]'
        )
        self.click_button('//div[text()="表达式列表"]/ancestor::div[@class="vxe-modal--box"]//i[contains(@class,"ivu-icon-md-close")]')
        self.click_button('(//div[@class="vxe-modal--footer"]//span[text()="确定"])[2]')
        sleep(1)

    def wait_for_loading_to_disappear(self, timeout=60):
        WebDriverWait(self.driver, timeout).until(
            EC.presence_of_element_located(
                (By.XPATH, '//div[contains(@style, "display: none") and div[@class="el-skeleton is-animated"]]'))
        )
        WebDriverWait(self.driver, timeout).until(
            EC.invisibility_of_element_located(
                (By.XPATH,
                 "(//div[contains(@class, 'vxe-loading') and contains(@class, 'vxe-table--loading') and contains(@class, 'is--visible')])[1]")
            )
        )

    def add_absolute_value(self, values):
        for value in values:
            # 根据传入的值动态点击
            self.click_button(
                f'//div[text()="{value} "]/following-sibling::div'
                '//i[@class="ivu-icon ivu-icon-md-albums"]'
            )
            # 点击高级
            self.click_button('//div[text()=" 高级 "]')
            # 双击取得绝对值
            element = self.get_find_element_xpath(
                '//span[text()="取得绝对值"]'
            )
            actions = ActionChains(self.driver)
            actions.double_click(element).perform()
            # 点击确定
            self.click_ok_button()

    def get_element_text_list(self, values):
        """
        根据传入的名称列表，获取对应元素的文本

        :param values: 例如 ['a', 'b']
        :return: 文本列表
        """
        result = []

        for value in values:
            text = self.get_find_element_xpath(
                f'//div[text()="{value} "]/following-sibling::div//p'
            ).text
            result.append(text)

        return result
