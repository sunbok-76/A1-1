import tkinter as tk
from tkinter import scrolledtext
import threading
import time
import requests
from urllib.parse import urlparse, urljoin

from playwright.sync_api import sync_playwright


class Pathfinder76:

    def __init__(self, root):
        self.root = root
        self.root.title("pathfinder76")
        self.root.geometry("650x550")

        self.running = False

        # 키워드 A 입력
        tk.Label(
            root,
            text="검색 키워드 A (최대 3개)"
        ).pack()

        self.keyword_entries = []

        for _ in range(3):
            e = tk.Entry(
                root,
                width=60
            )
            e.pack()
            self.keyword_entries.append(e)


        # 도메인 B 입력
        tk.Label(
            root,
            text="대상 도메인 B (최대 3개)"
        ).pack()

        self.domain_entries = []

        for _ in range(3):
            e = tk.Entry(
                root,
                width=60
            )
            e.pack()
            self.domain_entries.append(e)


        # 버튼
        tk.Button(
            root,
            text="시작",
            command=self.start
        ).pack(pady=5)


        tk.Button(
            root,
            text="중지",
            command=self.stop
        ).pack()


        # 상태창
        self.log = scrolledtext.ScrolledText(
            root,
            width=75,
            height=18
        )

        self.log.pack(
            pady=10
        )


    def write_log(self, msg):

        self.log.insert(
            tk.END,
            msg + "\n"
        )

        self.log.see(
            tk.END
        )


    def start(self):

        if self.running:
            return

        self.running = True

        thread = threading.Thread(
            target=self.run
        )

        thread.daemon = True
        thread.start()



    def stop(self):

        self.running = False

        self.write_log(
            "중지 요청"
        )


    def get_domain(self, url):

        try:

            host = urlparse(
                url
            ).netloc.lower()


            if host.startswith("www."):
                host = host[4:]


            return host


        except:

            return ""



    def check_site(self, url):

        try:

            start = time.time()

            response = requests.get(
                url,
                timeout=10,
                headers={
                    "User-Agent":
                    "Mozilla/5.0"
                }
            )

            elapsed = round(
                time.time() - start,
                2
            )


            return (
                True,
                response.status_code,
                elapsed
            )


        except Exception as e:

            return (
                False,
                str(e),
                0
            )



    def find_site(
        self,
        page,
        keyword,
        domains
    ):

        search_url = (
            "https://search.naver.com/"
            "search.naver?query="
            + keyword
        )


        self.write_log(
            f"네이버 검색 : {keyword}"
        )


        page.goto(
            search_url,
            wait_until="domcontentloaded"
        )


        time.sleep(2)


        links = page.locator(
            "a"
        ).evaluate_all(
            """
            els => els.map(
                e => e.href
            )
            """
        )


        for link in links:

            domain = self.get_domain(
                link
            )


            for target in domains:

                target = (
                    target
                    .replace(
                        "https://",
                        ""
                    )
                    .replace(
                        "http://",
                        ""
                    )
                    .replace(
                        "www.",
                        ""
                    )
                    .lower()
                )


                if domain == target:

                    return link


        return None



    def check_internal_pages(
        self,
        page,
        base_url
    ):

        self.write_log(
            "내부 페이지 검사 시작"
        )


        base_domain = self.get_domain(
            base_url
        )


        links = page.locator(
            "a"
        ).evaluate_all(
            """
            els => els.map(
                e => e.href
            )
            """
        )


        checked_urls = set()

        count = 0


        for link in links:


            if count >= 5:
                break


            # 상대 URL 처리
            link = urljoin(
                base_url,
                link
            )


            if link in checked_urls:
                continue


            checked_urls.add(
                link
            )


            if self.get_domain(link) != base_domain:
                continue


            ok, status, sec = (
                self.check_site(
                    link
                )
            )


            if ok:

                self.write_log(
                    f"[내부페이지 OK] "
                    f"{link} "
                    f"{status} "
                    f"{sec}초"
                )

            else:

                self.write_log(
                    f"[내부페이지 오류] "
                    f"{link} "
                    f"{status}"
                )


            count += 1



    def run(self):

        self.write_log(
            "작업 시작"
        )


        keywords = [
            e.get()
            for e in self.keyword_entries
            if e.get()
        ]


        domains = [
            e.get()
            for e in self.domain_entries
            if e.get()
        ]


        if not keywords or not domains:

            self.write_log(
                "키워드와 도메인을 입력하세요."
            )

            self.running = False
            return



        with sync_playwright() as p:


            browser = p.chromium.launch(
                headless=False,
                channel="chrome",
                slow_mo=1000
            )


            page = browser.new_page()



            for keyword in keywords:


                if not self.running:
                    break


                url = self.find_site(
                    page,
                    keyword,
                    domains
                )


                if url:


                    self.write_log(
                        f"사이트 발견 : {url}"
                    )


                    ok, status, sec = (
                        self.check_site(
                            url
                        )
                    )


                    if ok:

                        self.write_log(
                            f"기본 점검 OK "
                            f"{status} "
                            f"{sec}초"
                        )


                        page.goto(
                            url,
                            wait_until=
                            "domcontentloaded"
                        )


                        time.sleep(2)


                        self.check_internal_pages(
                            page,
                            url
                        )


                    else:

                        self.write_log(
                            f"접속 실패 : {status}"
                        )


                else:

                    self.write_log(
                        "대상 사이트 없음"
                    )



            browser.close()



        self.running = False


        self.write_log(
            "작업 완료"
        )



if __name__ == "__main__":

    root = tk.Tk()

    app = Pathfinder76(
        root
    )

    root.mainloop()
