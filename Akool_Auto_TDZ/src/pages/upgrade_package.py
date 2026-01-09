import asyncio
from src.pages.base_page import BasePage
from src.utils.logger import logger
import sys
import os
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", ".."))
if project_root not in sys.path:
    sys.path.append(project_root)

from src.pages.base_page import BasePage
from src.utils.logger import logger
from src.data.database import DatabaseManager
from playwright.async_api import async_playwright
class UpgradePackage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.config_element()
        self.config_element_payment_actions()

    def config_element(self):
        # Nút Upgrade ngoài Dashboard
        self.SELECTOR_BTN_UPGRADE = 'button:has(svg[data-name="upgrade"])'
        # Nút xác nhận Activate Trial (có icon warn)
        self.SELECTOR_BTN_ACTIVATE_TRIAL = '//button[.//svg[@data-name="warn"]]'
        

    def config_element_payment_actions(self):
        # Nút chọn phương thức thanh toán thẻ
        self.SELECTOR_BTN_PAYMENT_CARD = 'button[data-testid="card-accordion-item-button"]'
        # Các ô nhập liệu
        self.SELECTOR_INPUT_CARD_NUMBER = "#cardNumber"
        self.SELECTOR_INPUT_CARD_EXPIRY = "#cardExpiry"
        self.SELECTOR_INPUT_CARD_CVC = "#cardCvc"
        self.SELECTOR_INPUT_BILLING_NAME = "#billingName"
        # Nút thanh toán cuối cùng
        self.SELECTOR_BTN_SUBMIT_PAYMENT = 'button[data-testid="hosted-payment-submit-button"]'

    async def open_upgrade_popup(self):
        """Bước 1: Mở popup nâng cấp và chọn gói dùng thử"""
        try:
            logger.info("🚀 Đang tìm nút Upgrade...")
            await self.click_element(self.SELECTOR_BTN_UPGRADE)
            await asyncio.sleep(2)

            logger.info("🔥 Đang bấm nút Activate Trial...")
            await self.click_element(self.SELECTOR_BTN_ACTIVATE_TRIAL)
            await asyncio.sleep(3) # Chờ load form thanh toán
        except Exception as e:
            logger.error(f"❌ Lỗi mở popup upgrade: {e}")

    async def select_card_method(self):
        """Bước 2: Chọn phương thức thanh toán là Thẻ"""
        try:
            logger.info("💳 Đang chọn phương thức thanh toán: Thẻ")
            # Click vào nút chọn thẻ
            await self.click_element(self.SELECTOR_BTN_PAYMENT_CARD)
            await asyncio.sleep(1)
        except Exception as e:
            logger.error(f"❌ Lỗi chọn phương thức thanh toán: {e}")

    async def fill_payment_info(self, name, cc_num, exp_date, cvc):
        """Bước 3: Điền thông tin thẻ"""
        try:
            logger.info(f"✍️ Đang nhập thông tin thẻ: {cc_num[:4]}************")
            
            # Nhập Tên
            await self.page.locator(self.SELECTOR_INPUT_BILLING_NAME).fill(name)
            
            # Nhập Số thẻ (Fill cho nhanh)
            await self.page.locator(self.SELECTOR_INPUT_CARD_NUMBER).fill(cc_num)
            await asyncio.sleep(0.5)

            # Nhập Ngày hết hạn (Dùng type để web tự thêm dấu /)
            await self.page.locator(self.SELECTOR_INPUT_CARD_EXPIRY).type(exp_date, delay=100)
            await asyncio.sleep(0.5)

            # Nhập CVC (Dùng type)
            await self.page.locator(self.SELECTOR_INPUT_CARD_CVC).type(cvc, delay=100)
            
            logger.success("✅ Đã điền xong thông tin thẻ.")
        except Exception as e:
            logger.error(f"❌ Lỗi nhập liệu thẻ: {e}")

    async def submit_order(self):
        """Bước 4: Bấm nút thanh toán cuối cùng"""
        try:
            logger.info("💰 Đang bấm nút Xác nhận thanh toán...")
            # Chờ 2s để nút active (hết trạng thái incomplete)
            await asyncio.sleep(2)
            
            await self.click_element(self.SELECTOR_BTN_SUBMIT_PAYMENT)
            logger.info("⏳ Đang chờ xử lý giao dịch...")
            
            # Có thể thêm wait_for_url hoặc wait_for_selector ở đây để xác nhận thành công
        except Exception as e:
            logger.error(f"❌ Lỗi bấm nút thanh toán: {e}")

    async def run_upgrade_workflow(self, card_data):
        """Chạy toàn bộ quy trình"""
        await self.open_upgrade_popup()
        await self.select_card_method()
        await self.fill_payment_info(
            name=card_data['name'],
            cc_num=card_data['cc'],
            exp_date=card_data['exp'],
            cvc=card_data['cvc']
        )
        await self.submit_order()

async def main_test():
    print("\n" + "="*50)
    print("🛠️  CHẾ ĐỘ DEBUG: CHẠY TRỰC TIẾP FILE UPGRADE_PAGE")
    print("="*50 + "\n")

    # 1. Kết nối Database lấy thẻ
    db = DatabaseManager()
    cards = db.get_live_cards(limit=1)
    
    if not cards:
        logger.error("❌ Hết thẻ Live! Hãy chạy tool Get/Check Card trước.")
        return

    card_to_test = cards[0]
    logger.info(f"💎 Sẽ test với thẻ: {card_to_test['cc']}")

    # 2. Mở trình duyệt
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, args=["--start-maximized"])
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()

        # 3. Vào trang và chờ đăng nhập
        target_url = "https://akool.com/dashboard"
        logger.info(f"🌍 Đang mở: {target_url}")
        await page.goto(target_url)

        print("\n" + "!"*60)
        print("⚠️  VUI LÒNG ĐĂNG NHẬP THỦ CÔNG VÀO AKOOL NGAY BÂY GIỜ!")
        print("👉 Sau khi vào Dashboard thành công, hãy quay lại đây bấm ENTER.")
        print("!"*60 + "\n")
        
        input("⌨️  Bấm ENTER để BẮT ĐẦU chạy bot... >> ")

        # 4. Chạy bot
        try:
            bot = UpgradePackage(page)
            await bot.run_upgrade_workflow(card_to_test)
            
            # Nếu chạy đến đây không lỗi -> Thành công
            logger.success("🎉 Quy trình chạy xong. Đang cập nhật trạng thái thẻ...")
            db.mark_card_as_used(card_to_test['cc'])
            
            print("🛑 Đang treo máy 5 phút để bạn xem kết quả...")
            await asyncio.sleep(300)

        except Exception as e:
            logger.error(f"💥 Debug thất bại: {e}")
            await asyncio.sleep(10) # Treo 10s để đọc lỗi

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main_test())