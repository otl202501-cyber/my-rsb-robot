
from robocorp.tasks import task
import tkinter as tk
from tkinter import messagebox

@task
def show_message_box():
    root = tk.Tk()
    root.withdraw()  # 메인 윈도우 숨기기
    messagebox.showinfo("알림", "Hello World! 진짜 화면에 나타났습니다.")
    root.destroy()

if __name__ == "__main__":
    show_message_box()
