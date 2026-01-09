import asyncio
import os
import sys
import random
root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if root_path not in sys.path:
    sys.path.append(root_path)
from src.core.browser_factory import BrowserFactory
from playwright.async_api import async_playwright
from src.pages.base_page import BasePage
from src.utils.logger import logger
from src.data.database import DatabaseManager
class VisatkPage(BasePage):
    def __init__(self, page, bin, quantity):
        super().__init__(page)
        self.bin = bin
        self.quantity = quantity
        self.target_page_get_card = "https://www.visatk.com/vcc/"
        self.target_page_check_card = "https://mock.payate.com/"
        self.card_generate = []
        self.card_active = []
        self.config_element_get_card()
        self.config_element_check_card() # Khởi tạo luôn cả 2

    def config_element_get_card(self):
        self.SELECTOR_BIN = "#bin"
        self.SELECTOR_QUANTITY = "#quantity"
        self.SELECTOR_SUBMIT = 'button[type="submit"]'
        self.SELECTOR_RESULT = '#result'

    def config_element_check_card(self):
        self.SELECTOR_INPUT_CARD = 'textarea[name="cc"]'
        self.SELECTOR_START = 'button[name="valid"]'
        self.SELECTOR_CARD_LIVE = '.badge.live'
        self.SELECTOR_CARD_DIE = '.badge.die'
        self.SELECTOR_CARD_UNKNOW  = '.badge.unknown'
        self.SELECTOR_PANEL_LIVE = '.panel-body.success'
        self.SELECTOR_PANEL_DIE = '.panel-body.danger'
        self.SELECTOR_PANEL_UNKNOWN = '.panel-body.warning'

    def generate_fake_name(self):
        """Tạo một tên giả ngẫu nhiên từ danh sách có sẵn."""
        first_names = ["James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda", "William", "Elizabeth"]
        last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez"]
        
        # Trả về định dạng: Tên + Họ (Ví dụ: James Brown)
        return f"{random.choice(first_names)} {random.choice(last_names)}"

    async def extract_and_save_all_results(self, db_manager: DatabaseManager):
        """Quét và lưu toàn bộ kết quả Live, Die, Unknown vào DB"""
        mapping = {
            self.SELECTOR_PANEL_LIVE: "live",
            self.SELECTOR_PANEL_DIE: "die",
            self.SELECTOR_PANEL_UNKNOWN: "unknown"
        }

    async def get_card_workflow(self):
        """Quy trình lấy thẻ: Đã sửa lỗi cuộn và lỗi rỗng dữ liệu"""
        try:
            logger.info(f"🚀 Mở trang lấy thẻ: {self.target_page_get_card}")
            await self.navigate(self.target_page_get_card)
            
            await self.input_text(self.SELECTOR_BIN, str(self.bin))
            await self.input_text(self.SELECTOR_QUANTITY, str(self.quantity))
            
            logger.info("🖱️ Đang nhấn nút Submit...")
            await self.page.click(self.SELECTOR_SUBMIT, force=True)
            
            logger.info("⏳ Đang đợi server trả kết quả thẻ...")
            try:
                await self.page.wait_for_function(
                    f"document.querySelector('{self.SELECTOR_RESULT}').value.trim().length > 0",
                    timeout=20000
                )
            except Exception:
                logger.error("❌ Quá thời gian chờ nhưng không có dữ liệu trả về.")
                return []

            raw_data = await self.get_value(self.SELECTOR_RESULT)
            if raw_data:
                self.card_generate = [line.strip() for line in raw_data.split('\n') if line.strip()]
                logger.success(f"🎉 Đã lấy được {len(self.card_generate)} thẻ!")
                return self.card_generate
            return []
        except Exception as e:
            logger.error(f"❌ Lỗi quy trình lấy thẻ: {e}")
            return []

    async def check_card_workflow(self, db_manager: DatabaseManager):
        """Quy trình kiểm tra thẻ: Chờ check xong và lưu vào Database"""
        if not self.card_generate:
            logger.warning("⚠️ Không có thẻ nào để kiểm tra!")
            return

        try:
            logger.info(f"🔍 Chuyển sang trang Check Card: {self.target_page_check_card}")
            await self.navigate(self.target_page_check_card)
            
            cards_text = "\n".join(self.card_generate)
            total_input = len(self.card_generate)
            
            await self.paste_text(self.SELECTOR_INPUT_CARD, cards_text)
            await asyncio.sleep(1)
            await self.click_element(self.SELECTOR_START)
            logger.info(f"⚡ Đã bắt đầu tiến trình Check {total_input} thẻ...")
            
            while True:
                try:
                    # Lấy số lượng từ các badge
                    live_str = await self.page.locator(self.SELECTOR_CARD_LIVE).inner_text()
                    die_str = await self.page.locator(self.SELECTOR_CARD_DIE).inner_text()
                    unknown_str = await self.page.locator(self.SELECTOR_CARD_UNKNOW).inner_text()

                    live = int(live_str) if live_str.strip().isdigit() else 0
                    die = int(die_str) if die_str.strip().isdigit() else 0
                    unknown = int(unknown_str) if unknown_str.strip().isdigit() else 0

                    # Tính tổng tiến độ: $processed = live + die + unknown$
                    processed = live + die + unknown
                    
                    print(f"\r⏳ Tiến độ: {processed}/{total_input} (Live: {live} | Die: {die} | Unknow: {unknown})", end="")

                    if processed >= total_input:
                        print("")
                        logger.success("✅ Đã hoàn tất quá trình Check!")
                        break
                    
                    await asyncio.sleep(2)
                except Exception:
                    await asyncio.sleep(2)

            # SAU KHI XONG: Gọi hàm lưu vào Database
            await self.extract_and_save_all_results(db_manager)

        except Exception as e:
            logger.error(f"❌ Lỗi quy trình check thẻ: {e}")
        
    async def extract_and_save_all_results(self, db_manager: DatabaseManager):
        """Chỉ trích xuất và lưu những thẻ có trạng thái LIVE vào Database."""
        selector = self.SELECTOR_PANEL_LIVE
        status = "live"
        
        total_saved = 0
        if await self.is_visible(selector):
            rows = self.page.locator(f"{selector} div")
            count = await rows.count()
            
            for i in range(count):
                raw_text = await rows.nth(i).inner_text()
                if raw_text.strip():
                    fake_name = self.generate_fake_name()
                    card_data = raw_text.split('|', 1)[-1].strip() if '|' in raw_text else raw_text
                    db_manager.save_parsed_card(card_data, self.bin, status, fake_name)
                    total_saved += 1
        
        logger.success(f"💾 Đã lọc và lưu thành công {total_saved} thẻ LIVE vào Database.")
        return total_saved

async def run_single_bot(p, task_id, total_threads, bin_code, quantity):
    factory = BrowserFactory(total_threads=total_threads)
    
    # KHỞI TẠO DB TẠI ĐÂY: database.py nằm ở src/data/
    db = DatabaseManager() 
    
    browser, context = await factory.create_browser(p, task_id=task_id)
    page = await context.new_page()

    try:
        logger.info(f"🧵 [Thread {task_id}] --- BẮT ĐẦU TEST VISATK PAGE ---")
        bot = VisatkPage(page, bin=bin_code, quantity=quantity)
        
        cards = await bot.get_card_workflow()
        
        if cards:
            # TRUYỀN DB VÀO ĐÂY
            await bot.check_card_workflow(db) 
            await asyncio.sleep(5) 
        else:
            logger.warning(f"⚠️ [Thread {task_id}] Không lấy được thẻ từ Visatk.")

    except Exception as e:
        logger.error(f"💥 [Thread {task_id}] Lỗi không xác định: {e}")
    finally:
        await browser.close()

# --- HÀM CHÍNH ĐIỀU PHỐI 4 LUỒNG ---
async def test_main():
    TOTAL_THREADS = 1 #
    BIN_CODE = "41546444065"
    QUANTITY = 100

    async with async_playwright() as p:
        logger.info(f"🔥 Đang khởi chạy đồng loạt {TOTAL_THREADS} luồng...")
        
        # Tạo danh sách các tác vụ (tasks)
        tasks = []
        for i in range(1, TOTAL_THREADS + 1):
            # Mỗi task nhận một task_id duy nhất từ 1 đến 4 để chia lưới màn hình
            task = run_single_bot(p, task_id=i, total_threads=TOTAL_THREADS, bin_code=BIN_CODE, quantity=QUANTITY)
            tasks.append(task)
        
        # CHẠY ĐỒNG THỜI TẤT CẢ CÁC LUỒNG
        await asyncio.gather(*tasks)

if __name__ == "__main__":
    try:
        asyncio.run(test_main())
    except KeyboardInterrupt:
        logger.warning("👋 Đã dừng tool theo yêu cầu người dùng.")