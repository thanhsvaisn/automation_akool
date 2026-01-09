import asyncio
from playwright.async_api import Page, Response
from src.utils.logger import logger
import os
import time

class BasePage:
    def __init__(self, page: Page):
        self.page = page
        self.timeout = 30000 

    async def navigate(self, url: str) -> Response:
        """Truy cập URL với log chi tiết thời gian phản hồi."""
        logger.info(f"🚀 Đang điều hướng tới: {url}")
        start_time = time.perf_counter()
        try:
            response = await self.page.goto(url, wait_until="networkidle", timeout=self.timeout)
            duration = time.perf_counter() - start_time
            logger.success(f"✅ Tải trang thành công trong {duration:.2f}s | Status: {response.status if response else 'N/A'}")
            return response
        except Exception as e:
            logger.error(f"❌ Thất bại khi mở trang {url}: {e}")
            await self.take_screenshot("nav_error")
            raise e

    async def wait_for_element(self, selector: str, state: str = "visible"):
        """Đợi phần tử với log trạng thái chi tiết."""
        logger.debug(f"🔍 Đang quét phần tử: {selector} (Trạng thái: {state})")
        try:
            element = await self.page.wait_for_selector(selector, state=state, timeout=self.timeout)
            logger.debug(f"✔️ Đã tìm thấy: {selector}")
            return element
        except Exception:
            logger.error(f"⏱️ Quá thời gian ({self.timeout}ms)! Không tìm thấy: {selector}")
            await self.take_screenshot(f"timeout_{selector.replace(' ', '_').replace('.', '').replace('#', '')}")
            raise

    async def click_element(self, selector: str):
        """Click kèm theo log xác nhận thành công/thất bại."""
        await self.wait_for_element(selector)
        await self.scroll_to_element(selector)
        try:
            await asyncio.sleep(0.5)
            logger.info(f"🖱️ Đang click vào: {selector}")
            await self.page.click(selector)
            logger.success(f"✔️ Đã click thành công: {selector}")
            await asyncio.sleep(0.5) # Delay nhẹ để UI phản hồi
        except Exception as e:
            logger.error(f"⚠️ Lỗi khi click {selector}: {e}")
            await self.take_screenshot(f"click_fail_{selector}")
            raise

    async def input_text(self, selector: str, text: str, delay: int = 50):
        """Nhập liệu với log chi tiết giá trị đầu vào."""
        await self.wait_for_element(selector)
        try:
            logger.info(f"⌨️ Đang nhập dữ liệu vào {selector}...")
            await self.page.fill(selector, "") 
            await self.page.type(selector, text, delay=delay)
            logger.success(f"⌨️ Đã nhập xong: [ {text} ] vào {selector}")
        except Exception as e:
            logger.error(f"❌ Lỗi nhập liệu tại {selector}: {e}")
            await self.take_screenshot(f"input_fail_{selector}")
            raise

    async def get_value(self, selector: str) -> str:
        """Lấy giá trị từ input/textarea với log kết quả."""
        await self.wait_for_element(selector)
        try:
            logger.info(f"📄 Đang trích xuất dữ liệu từ: {selector}")
            value = await self.page.input_value(selector)
            if value:
                logger.success(f"✅ Đã lấy thành công {len(value)} ký tự từ {selector}")
            else:
                logger.warning(f"⚠️ Phần tử {selector} hiện đang rỗng.")
            return value
        except Exception as e:
            logger.error(f"❌ Không thể lấy dữ liệu từ {selector}: {e}")
            return ""

    async def upload_file(self, selector: str, file_path: str):
        """Log chi tiết quá trình upload file và kiểm tra tồn tại."""
        if not os.path.exists(file_path):
            logger.error(f"📁 LỖI: File không tồn tại tại: {file_path}")
            return

        await self.wait_for_element(selector)
        try:
            file_name = os.path.basename(file_path)
            logger.info(f"📤 Đang upload: {file_name}")
            await self.page.set_input_files(selector, file_path)
            logger.success(f"✅ Đã upload hoàn tất: {file_name}")
        except Exception as e:
            logger.error(f"❌ Lỗi khi upload file vào {selector}: {e}")

    async def wait_for_download(self, click_selector: str, save_path: str):
        """Quản lý tiến trình tải xuống với log thời gian."""
        logger.info(f"⏳ Đang chờ hệ thống xử lý file để tải xuống...")
        try:
            async with self.page.expect_download(timeout=600000) as download_info:
                await self.page.click(click_selector)
            
            download = await download_info.value
            await download.save_as(save_path)
            logger.success(f"💾 TẢI THÀNH CÔNG: {os.path.basename(save_path)}")
        except Exception as e:
            logger.error(f"❌ Lỗi trong quá trình tải xuống: {e}")

    async def take_screenshot(self, name: str):
        """Chụp ảnh màn hình lưu vào data/logs với timestamp."""
        if not os.path.exists("data/logs"):
            os.makedirs("data/logs")
            
        timestamp = time.strftime("%H%M%S")
        path = f"data/logs/err_{name}_{timestamp}.png"
        await self.page.screenshot(path=path)
        logger.warning(f"📸 Đã lưu ảnh chụp lỗi: {path}")

    async def is_visible(self, selector: str) -> bool:
        """Kiểm tra nhanh sự tồn tại của phần tử (không throw error)."""
        visible = await self.page.is_visible(selector)
        if visible:
            logger.debug(f"👀 Phần tử hiển thị: {selector}")
        else:
            logger.debug(f"🙈 Phần tử không hiển thị: {selector}")
        return visible
    
    async def scroll_to_element(self, selector: str):
        """
        Cuộn chuột đến vị trí của phần tử một cách chuyên nghiệp.
        """
        try:
            await self.page.wait_for_selector(selector, state="attached", timeout=5000)
            
            await self.page.locator(selector).scroll_into_view_if_needed(timeout=5000)
            logger.debug(f"📜 Đã cuộn đến phần tử (Playwright): {selector}")
            
        except Exception:
            logger.warning(f"⚠️ Playwright không thể cuộn đến {selector}, thử dùng JavaScript...")
            try:
                await self.page.evaluate(
                    f"document.querySelector('{selector}').scrollIntoView({{behavior: 'smooth', block: 'center'}});"
                )
                logger.success(f"✔️ Đã cuộn thành công bằng JS: {selector}")
            except Exception as e:
                logger.error(f"❌ Cả 2 phương pháp cuộn đều thất bại cho {selector}: {e}")

    async def paste_text(self, selector: str, text: str):
        """Đổ toàn bộ dữ liệu vào ô nhập liệu ngay lập tức (Paste)."""
        await self.wait_for_element(selector)
        await self.scroll_to_element(selector)
        try:
            logger.info(f"📋 Đang Paste dữ liệu vào {selector} (Độ dài: {len(text)} ký tự)")
            await self.page.fill(selector, text)
            logger.success(f"✅ Đã dán dữ liệu thành công vào {selector}")
        except Exception as e:
            logger.error(f"❌ Lỗi khi dán dữ liệu vào {selector}: {e}")
            raise