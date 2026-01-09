import asyncio
from playwright.async_api import async_playwright
from src.core.browser_factory import BrowserFactory
from src.pages.visatk_get_card import VisatkPage
from src.utils.logger import logger

class BotManager:
    def __init__(self, bin_list: list, quantity: int, total_threads: int = 4):
        self.bin_list = bin_list
        self.quantity = quantity
        self.total_threads = total_threads
        self.factory = BrowserFactory(total_threads=total_threads)

    async def _run_task(self, p, task_id, bin_code):
        """
        Quy trình khép kín cho một luồng: 
        Khởi tạo -> Lấy thẻ -> Check thẻ -> Đóng
        """
        browser, context = await self.factory.create_browser(p, task_id)
        page = await context.new_page()
        
        try:
            logger.info(f"🧵 [Thread {task_id}] Bắt đầu quy trình với BIN: {bin_code}")
            bot = VisatkPage(page, bin=bin_code, quantity=self.quantity)
            
            cards = await bot.get_card_workflow()
            
            if cards and len(cards) > 0:
                logger.success(f"🧵 [Thread {task_id}] Đã lấy được {len(cards)} thẻ. Chuẩn bị check...")
                
                await bot.check_card_workflow()
                
                logger.info(f"🧵 [Thread {task_id}] Đang trong tiến trình check, đợi 60s...")
                await asyncio.sleep(60) 
            else:
                logger.warning(f"🧵 [Thread {task_id}] Không lấy được thẻ từ Visatk, bỏ qua bước check.")

        except Exception as e:
            logger.error(f"❌ [Thread {task_id}] Lỗi nghiêm trọng: {e}")
        finally:
            await browser.close()
            logger.info(f"🏁 [Thread {task_id}] Đã giải phóng tài nguyên.")

    async def run_all(self):
        """Kích hoạt đồng thời tất cả các luồng"""
        async with async_playwright() as p:
            logger.info(f"🔥 HỆ THỐNG ĐANG KHỞI CHẠY {self.total_threads} LUỒNG SONG SONG...")
            tasks = []
            
            for i in range(1, self.total_threads + 1):
                bin_item = self.bin_list[(i-1) % len(self.bin_list)]
                
                task = self._run_task(p, i, bin_item)
                tasks.append(task)
            
            await asyncio.gather(*tasks)