# main.py - اپ محاسبه عبور ستاره‌ها با تم نجومی، پشتیبانی فارسی، GPS، سیستم هشدار و آمادگی برای APK
# این کد با Kivy و KivyMD نوشته شده. برای ساخت APK، از Buildozer استفاده کنید.
# پیش‌نیازها: pip install kivy kivymd plyer astropy requests
# برای فونت فارسی: فایل vazir.ttf رو در فولدر پروژه بگذارید.
# برای APK: در buildozer.spec، requirements رو تنظیم کنید: kivy,kivymd,plyer,astropy,requests,pillow,arabic_reshaper,bidi

import kivy
kivy.require('2.3.0')  # نسخه Kivy

from kivy.app import App
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.popup import Popup
from kivy.uix.image import Image
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.core.window import Window
from kivy.lang import Builder

from kivymd.app import MDApp
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.snackbar import Snackbar
from kivymd.theming import ThemeManager

from plyer import gps, notification
import astropy.coordinates as coord
from astropy.time import Time
import astropy.units as u
from datetime import datetime
import threading
import arabic_reshaper
from bidi.algorithm import get_display

# KV string برای رابط کاربری با تم نجومی
Builder.load_string('''
<MainScreen>:
    orientation: 'vertical'
    padding: 10
    spacing: 10
    
    MDLabel:
        id: title_label
        text: "اپ محاسبه عبور ستاره‌ها"
        halign: 'center'
        font_size: '24sp'
        bold: True
    
    MDLabel:
        id: gps_label
        text: "موقعیت GPS: در حال دریافت..."
        halign: 'center'
    
    MDRaisedButton:
        text: "محاسبه عبور ستاره"
        on_press: root.calculate_transit()
    
    MDLabel:
        id: result_label
        text: "نتایج: "
        halign: 'center'
    
    MDRaisedButton:
        text: "فعال کردن هشدار"
        on_press: root.enable_alert()
''')

class MainScreen(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.lat = None
        self.lon = None
        self.alert_enabled = False
        self.gps_thread = None
        self.alert_thread = None

    def on_kv_post(self, base_widget):
        # تنظیم تم نجومی (پس‌زمینه تاریک با ستاره‌ها)
        with self.canvas.before:
            Color(0.05, 0.05, 0.1, 1)  # رنگ آبی تیره نجومی
            self.rect = Rectangle(size=self.size, pos=self.pos)
        self.bind(size=self._update_rect, pos=self._update_rect)
        
        # اضافه کردن تصویر ستاره‌ها اگر بخواهید (فایل stars.png رو اضافه کنید)
        # self.add_widget(Image(source='stars.png', allow_stretch=True, keep_ratio=False))

    def _update_rect(self, instance, value):
        self.rect.pos = instance.pos
        self.rect.size = instance.size

    def calculate_transit(self):
        if self.lat is None or self.lon is None:
            Snackbar(text="موقعیت GPS دریافت نشده!").open()
            return
        
        try:
            # مثال: محاسبه عبور ستاره Sirius
            location = coord.EarthLocation(lat=self.lat*u.deg, lon=self.lon*u.deg)
            now = Time.now()
            sirius = coord.get_constellation(coord.get_body('sirius', now))
            altaz = sirius.transform_to(coord.AltAz(obstime=now, location=location))
            transit_time = now + (12 - altaz.az.hourangle) * u.hour  # تقریبی
            
            result_text = f"زمان تقریبی عبور Sirius: {transit_time.iso}"
            self.ids.result_label.text = get_display(arabic_reshaper.reshape(result_text))
            Snackbar(text="محاسبه انجام شد!").open()
        except Exception as e:
            Snackbar(text=f"خطا: {str(e)}").open()

    def enable_alert(self):
        self.alert_enabled = not self.alert_enabled
        status = "فعال" if self.alert_enabled else "غیرفعال"
        Snackbar(text=f"سیستم هشدار {status} شد.").open()
        
        if self.alert_enabled and not self.alert_thread:
            self.alert_thread = threading.Thread(target=self.monitor_alerts)
            self.alert_thread.start()

    def monitor_alerts(self):
        while self.alert_enabled:
            # سیستم هشدار اولیه: چک کردن رویدادهای نجومی (مثال ساده)
            now = datetime.now()
            if now.hour == 20:  # مثلاً هشدار در ساعت ۸ شب
                notification.notify(
                    title='هشدار نجومی',
                    message='زمان عبور ستاره نزدیک است!',
                    app_name='StarTransitApp'
                )
            Clock.schedule_once(lambda dt: None, 60)  # هر دقیقه چک کن

class StarTransitApp(MDApp):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.theme_cls.theme_style = "Dark"  # تم تاریک نجومی
        self.theme_cls.primary_palette = "Indigo"
        self.gps_configured = False

    def build(self):
        Window.size = (360, 640)  # اندازه موبایل برای تست
        self.screen = MainScreen()
        self.configure_gps()
        return self.screen

    def configure_gps(self):
        try:
            gps.configure(on_location=self.on_location, on_status=self.on_status)
            gps.start(minTime=1000, minDistance=0)
            self.gps_configured = True
        except NotImplementedError:
            Snackbar(text="GPS در این پلتفرم پشتیبانی نمی‌شود!").open()

    def on_location(self, **kwargs):
        self.screen.lat = kwargs.get('lat')
        self.screen.lon = kwargs.get('lon')
        gps_text = f"عرض جغرافیایی: {self.screen.lat} | طول جغرافیایی: {self.screen.lon}"
        self.screen.ids.gps_label.text = get_display(arabic_reshaper.reshape(gps_text))

    def on_status(self, stype, status):
        pass  # می‌تونید وضعیت GPS رو لاگ کنید

    def on_stop(self):
        if self.gps_configured:
            gps.stop()
        if self.screen.alert_thread:
            self.screen.alert_enabled = False

if __name__ == '__main__':
    StarTransitApp().run()
