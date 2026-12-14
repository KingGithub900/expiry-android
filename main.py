import os, json, shutil, uuid
from datetime import datetime, date
from kivy.app import App
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.utils import platform

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    def ar(s):
        return get_display(arabic_reshaper.reshape(str(s)))
except Exception:
    def ar(s):
        return str(s)

Window.clearcolor = (0.95, 0.96, 0.98, 1)

class ExpiryApp(App):
    def build(self):
        self.title = "نظام متابعة صلاحية المنتجات"
        self.data_dir = self.user_data_dir
        self.images_dir = os.path.join(self.data_dir, "uploads")
        os.makedirs(self.images_dir, exist_ok=True)
        self.json_path = os.path.join(self.data_dir, "products.json")
        self.products = self.load_products()
        self.editing_id = None
        self.selected_image = ""
        self.root_box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        header = Label(text=ar("نظام متابعة صلاحية المنتجات"), size_hint_y=None,
                       height=dp(48), font_size="21sp", bold=True,
                       color=(0.12,0.25,0.62,1))
        self.root_box.add_widget(header)
        self.form_area = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
        self.form_area.bind(minimum_height=self.form_area.setter("height"))
        self.name_in = self.make_input("اسم المنتج")
        self.note_in = self.make_input("وصف أو ملاحظة (اختياري)")
        self.number_in = self.make_input("الرقم الذي يخصم من تاريخ الصلاحية", input_filter="int")
        self.date_in = self.make_input("تاريخ الصلاحية YYYY-MM-DD")
        for w in (self.name_in, self.note_in, self.number_in, self.date_in):
            self.form_area.add_widget(w)
        buttons = GridLayout(cols=2, size_hint_y=None, height=dp(46), spacing=dp(6))
        self.image_btn = self.make_button("اختيار صورة", (0.35,0.42,0.55,1), self.choose_image)
        self.save_btn = self.make_button("حفظ المنتج", (0.08,0.52,0.25,1), self.save_product)
        buttons.add_widget(self.image_btn); buttons.add_widget(self.save_btn)
        self.form_area.add_widget(buttons)
        self.root_box.add_widget(self.form_area)

        self.search_in = self.make_input("ابحث باسم المنتج أو الوصف أو الرقم")
        self.search_in.bind(text=lambda *_: self.refresh_lists())
        self.root_box.add_widget(self.search_in)

        self.expired_title = Label(text="", size_hint_y=None, height=dp(32),
                                   color=(0.65,0.12,0.12,1), bold=True)
        self.root_box.add_widget(self.expired_title)
        self.expired_scroll = ScrollView(size_hint_y=0.32)
        self.expired_list = GridLayout(cols=1, spacing=dp(5), size_hint_y=None)
        self.expired_list.bind(minimum_height=self.expired_list.setter("height"))
        self.expired_scroll.add_widget(self.expired_list)
        self.root_box.add_widget(self.expired_scroll)

        self.all_title = Label(text=ar("المنتجات المسجلة - تعديل وحذف"), size_hint_y=None,
                               height=dp(30), color=(0.12,0.25,0.62,1), bold=True)
        self.root_box.add_widget(self.all_title)
        self.all_scroll = ScrollView()
        self.all_list = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        self.all_list.bind(minimum_height=self.all_list.setter("height"))
        self.all_scroll.add_widget(self.all_list)
        self.root_box.add_widget(self.all_scroll)
        self.refresh_lists()
        return self.root_box

    def make_input(self, hint, input_filter=None):
        w = TextInput(hint_text=ar(hint), multiline=False, size_hint_y=None,
                      height=dp(44), padding=[dp(10),dp(10)], font_size="15sp")
        if input_filter:
            w.input_filter = input_filter
        return w

    def make_button(self, text, color, callback):
        b = Button(text=ar(text), size_hint_y=None, height=dp(42),
                   background_normal="", background_color=color,
                   color=(1,1,1,1), font_size="14sp")
        b.bind(on_release=lambda *_: callback())
        return b

    def load_products(self):
        try:
            with open(self.json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def persist(self):
        temp = self.json_path + ".tmp"
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(self.products, f, ensure_ascii=False, indent=2)
        os.replace(temp, self.json_path)

    def choose_image(self):
        try:
            from plyer import filechooser
            filechooser.open_file(on_selection=self.image_selected)
        except Exception:
            self.show_message("تعذر فتح معرض الصور على هذا الجهاز.")

    def image_selected(self, selection):
        if not selection:
            return
        src = selection[0]
        try:
            ext = os.path.splitext(src)[1].lower()
            if ext not in (".jpg", ".jpeg", ".png", ".webp"):
                self.show_message("اختر صورة JPG أو PNG أو WEBP.")
                return
            name = uuid.uuid4().hex + ext
            dest = os.path.join(self.images_dir, name)
            shutil.copy2(src, dest)
            self.selected_image = name
            self.image_btn.text = ar("تم اختيار الصورة")
        except Exception as e:
            self.show_message("تعذر نسخ الصورة: " + str(e))

    def valid_date(self, value):
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            return None

    def save_product(self):
        name = self.name_in.text.strip()
        note = self.note_in.text.strip()
        raw_num = self.number_in.text.strip()
        raw_date = self.date_in.text.strip()
        d = self.valid_date(raw_date)
        if not name or not raw_num.isdigit() or not d:
            self.show_message("أدخل اسم المنتج ورقماً صحيحاً وتاريخاً بصيغة YYYY-MM-DD.")
            return
        image = self.selected_image
        if self.editing_id is not None:
            p = next((x for x in self.products if x["id"] == self.editing_id), None)
            if p is None:
                self.show_message("المنتج غير موجود.")
                return
            old_image = p.get("image", "")
            p.update({"text_one":name, "text_two":note, "product_number":int(raw_num),
                      "expiry_date":raw_date})
            if image:
                p["image"] = image
                self.remove_image(old_image)
            message = "تم تعديل المنتج بنجاح."
        else:
            self.products.append({"id":uuid.uuid4().hex, "image":image,
                                  "text_one":name, "text_two":note,
                                  "product_number":int(raw_num), "expiry_date":raw_date})
            message = "تمت إضافة المنتج بنجاح."
        self.persist()
        self.clear_form()
        self.refresh_lists()
        self.show_message(message)

    def clear_form(self):
        for w in (self.name_in, self.note_in, self.number_in, self.date_in):
            w.text = ""
        self.editing_id = None
        self.selected_image = ""
        self.image_btn.text = ar("اختيار صورة")
        self.save_btn.text = ar("حفظ المنتج")

    def remove_image(self, name):
        if name:
            path = os.path.join(self.images_dir, os.path.basename(name))
            if os.path.isfile(path):
                try: os.remove(path)
                except OSError: pass

    def edit_product(self, pid):
        p = next((x for x in self.products if x["id"] == pid), None)
        if not p: return
        self.editing_id = pid
        self.name_in.text = p.get("text_one","")
        self.note_in.text = p.get("text_two","")
        self.number_in.text = str(p.get("product_number",""))
        self.date_in.text = p.get("expiry_date","")
        self.selected_image = ""
        self.image_btn.text = ar("اختيار صورة جديدة (اختياري)")
        self.save_btn.text = ar("حفظ التعديلات")
        self.root_box.scroll_y = 1

    def delete_product(self, pid):
        p = next((x for x in self.products if x["id"] == pid), None)
        if not p: return
        self.products = [x for x in self.products if x["id"] != pid]
        self.remove_image(p.get("image",""))
        self.persist()
        self.refresh_lists()
        self.show_message("تم حذف المنتج.")

    def adjusted_date(self, p):
        d = self.valid_date(p.get("expiry_date",""))
        if not d: return None
        from datetime import timedelta
        return d - timedelta(days=int(p.get("product_number",0)))

    def refresh_lists(self):
        if not hasattr(self, "all_list"): return
        query = self.search_in.text.strip().lower() if hasattr(self, "search_in") else ""
        matches = [p for p in self.products if not query or query in
                   (p.get("text_one","")+" "+p.get("text_two","")+" "+str(p.get("product_number",""))).lower()]
        today = date.today()
        expired = [(p,self.adjusted_date(p)) for p in self.products]
        expired = [(p,d) for p,d in expired if d and d <= today]
        expired.sort(key=lambda item:item[1])
        self.expired_list.clear_widgets()
        self.expired_title.text = ar("المنتجات المنتهية أو المستحقة اليوم: %d" % len(expired))
        if not expired:
            self.expired_list.add_widget(Label(text=ar("لا توجد منتجات منتهية الصلاحية حالياً."),
                                               size_hint_y=None,height=dp(35),color=(0.3,0.4,0.5,1)))
        for p,d in expired:
            row = Label(text=ar("⚠ %s | الصلاحية: %s | التاريخ بعد الخصم: %s" %
                                (p.get("text_one",""),p.get("expiry_date",""),d.isoformat())),
                        size_hint_y=None,height=dp(48),color=(0.65,0.12,0.12,1),
                        text_size=(Window.width-dp(35),None), halign="right", valign="middle")
            self.expired_list.add_widget(row)

        self.all_list.clear_widgets()
        if not matches:
            self.all_list.add_widget(Label(text=ar("لا توجد منتجات مسجلة."),size_hint_y=None,
                                           height=dp(40),color=(0.3,0.4,0.5,1)))
        for p in sorted(matches,key=lambda x:x.get("expiry_date",""),reverse=True):
            card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(130),
                             padding=dp(7), spacing=dp(3))
            card.add_widget(Label(text=ar("%s  |  %s" % (p.get("text_one",""),p.get("text_two",""))),
                                  color=(0.1,0.2,0.35,1),size_hint_y=None,height=dp(28),
                                  text_size=(Window.width-dp(45),None),halign="right"))
            card.add_widget(Label(text=ar("الرقم: %s    تاريخ الصلاحية: %s" %
                                          (p.get("product_number",""),p.get("expiry_date",""))),
                                  color=(0.25,0.3,0.4,1),size_hint_y=None,height=dp(25)))
            actions = BoxLayout(size_hint_y=None,height=dp(38),spacing=dp(6))
            actions.add_widget(self.make_button("تعديل", (0.15,0.38,0.8,1),
                                                lambda pid=p["id"]:self.edit_product(pid)))
            actions.add_widget(self.make_button("حذف", (0.8,0.15,0.15,1),
                                                lambda pid=p["id"]:self.confirm_delete(pid)))
            card.add_widget(actions)
            self.all_list.add_widget(card)

    def confirm_delete(self, pid):
        content = BoxLayout(orientation="vertical",padding=dp(10),spacing=dp(10))
        content.add_widget(Label(text=ar("هل أنت متأكد من حذف هذا المنتج؟")))
        buttons = BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(8))
        pop = Popup(title=ar("تأكيد الحذف"),content=content,size_hint=(.85,.3))
        buttons.add_widget(self.make_button("إلغاء",(0.4,0.4,0.4,1),pop.dismiss))
        buttons.add_widget(self.make_button("حذف",(0.8,0.1,0.1,1),lambda:(pop.dismiss(),self.delete_product(pid))))
        content.add_widget(buttons)
        pop.open()

    def show_message(self, message):
        box = BoxLayout(orientation="vertical",padding=dp(10))
        box.add_widget(Label(text=ar(message)))
        pop = Popup(title=ar("تنبيه"),content=box,size_hint=(.85,.25))
        box.add_widget(self.make_button("حسناً",(0.15,0.38,0.8,1),pop.dismiss))
        pop.open()

if __name__ == "__main__":
    ExpiryApp().run()