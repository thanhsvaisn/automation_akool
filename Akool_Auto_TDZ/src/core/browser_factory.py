import math
from playwright.async_api import Playwright, Browser, BrowserContext
from src.utils.logger import logger

class BrowserFactory:
    def __init__(self, total_threads: int = 1):
        self.total_threads = total_threads
        self.SCREEN_W = 1920
        self.SCREEN_H = 1040

    async def create_browser(self, p: Playwright, task_id: int, proxy: dict = None) -> tuple[Browser, BrowserContext]:
        """
        Khởi tạo trình duyệt và context dựa trên task_id để chia lưới màn hình.
        """
        cols = math.ceil(math.sqrt(self.total_threads))
        rows = math.ceil(self.total_threads / cols)
        
        win_w = max(400, int(self.SCREEN_W / cols))
        win_h = max(400, int(self.SCREEN_H / rows))

        idx = (task_id - 1) % self.total_threads
        x = (idx % cols) * win_w
        y = (idx // cols) * win_h

        logger.info(f"🖥️ Task {task_id}: Kích thước {win_w}x{win_h} tại vị trí ({x}, {y})")

        args = [
            f"--window-size={win_w},{win_h}",
            f"--window-position={x},{y}",
            "--disable-infobars",
            "--mute-audio",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-blink-features=AutomationControlled",
            "--disable-extensions",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-gpu",
            "--disable-notifications",
            "--disable-backgrounding-occluded-windows",
            "--password-store=basic",
            "--lang=vi-VN",
        ]

        browser = await p.chromium.launch(headless=False, args=args)

        context = await browser.new_context(
            proxy=proxy,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            viewport={"width": win_w, "height": win_h},
            device_scale_factor=1,
            locale="vi-VN",
            timezone_id="Asia/Ho_Chi_Minh",
            has_touch=False
        )
        
        logger.success(f"🌐 Browser Instance {task_id} đã sẵn sàng (Proxy: {'Có' if proxy else 'Không'})")
        return browser, context