import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
from PIL import Image, ImageTk, ImageDraw
import json
import os

class ImageAnnotationTool:
    def __init__(self, root):
        self.root = root
        self.root.title("图像分割标注工具")
        self.root.geometry("1200x800")
        
        self.image_path = None
        self.original_image = None
        self.display_image = None
        self.tk_image = None
        self.image_scale = 1.0
        self.image_offset_x = 0
        self.image_offset_y = 0
        
        self.target_count = 0
        self.current_target_index = 0
        self.targets = []
        self.current_target_name = ""
        
        self.is_drawing = False
        self.current_points = []
        self.all_annotations = []
        
        self._setup_ui()
        self._bind_events()
    
    def _setup_ui(self):
        self.main_frame = tk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.control_frame = tk.Frame(self.main_frame)
        self.control_frame.pack(side=tk.TOP, fill=tk.X, pady=5)
        
        self.load_btn = tk.Button(self.control_frame, text="载入图像", command=self._load_image, width=12)
        self.load_btn.pack(side=tk.LEFT, padx=5)
        
        tk.Label(self.control_frame, text="目标数:").pack(side=tk.LEFT, padx=5)
        self.target_count_var = tk.StringVar(value="1")
        self.target_count_entry = tk.Entry(self.control_frame, textvariable=self.target_count_var, width=5)
        self.target_count_entry.pack(side=tk.LEFT, padx=5)
        
        self.set_count_btn = tk.Button(self.control_frame, text="设置目标数", command=self._set_target_count, width=12)
        self.set_count_btn.pack(side=tk.LEFT, padx=5)
        
        self.start_annotation_btn = tk.Button(self.control_frame, text="开始标注", command=self._start_annotation, width=12, state=tk.DISABLED)
        self.start_annotation_btn.pack(side=tk.LEFT, padx=5)
        
        self.finish_single_btn = tk.Button(self.control_frame, text="单次标注完成", command=self._finish_single_annotation, width=14, state=tk.DISABLED)
        self.finish_single_btn.pack(side=tk.LEFT, padx=5)
        
        self.save_btn = tk.Button(self.control_frame, text="保存JSON", command=self._save_json, width=12, state=tk.DISABLED)
        self.save_btn.pack(side=tk.LEFT, padx=5)
        
        self.status_frame = tk.Frame(self.main_frame)
        self.status_frame.pack(side=tk.TOP, fill=tk.X, pady=5)
        
        self.status_label = tk.Label(self.status_frame, text="状态: 等待载入图像", font=("Arial", 10), fg="blue")
        self.status_label.pack(side=tk.LEFT, padx=5)
        
        self.progress_label = tk.Label(self.status_frame, text="", font=("Arial", 10))
        self.progress_label.pack(side=tk.LEFT, padx=20)
        
        self.current_target_label = tk.Label(self.status_frame, text="", font=("Arial", 10, "bold"), fg="red")
        self.current_target_label.pack(side=tk.LEFT, padx=20)
        
        self.canvas_frame = tk.Frame(self.main_frame)
        self.canvas_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=10)
        
        self.canvas = tk.Canvas(self.canvas_frame, bg="gray", cursor="cross")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        self.info_frame = tk.Frame(self.main_frame)
        self.info_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5)
        
        self.info_label = tk.Label(self.info_frame, text="提示: 按住鼠标左键拖动绘制目标区域，松开后自动完成绘制", font=("Arial", 9), fg="gray")
        self.info_label.pack(side=tk.LEFT)
    
    def _bind_events(self):
        self.canvas.bind("<Button-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_move)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        self.root.bind("<Configure>", self._on_window_resize)
    
    def _load_image(self):
        file_path = filedialog.askopenfilename(
            title="选择图像文件",
            filetypes=[("图像文件", "*.jpg *.jpeg *.png *.bmp *.gif"), ("所有文件", "*.*")]
        )
        
        if file_path:
            self.image_path = file_path
            try:
                self.original_image = Image.open(file_path).convert("RGBA")
                self._display_image()
                self.start_annotation_btn.config(state=tk.NORMAL)
                self.status_label.config(text=f"状态: 已载入图像 - {os.path.basename(file_path)}")
                self._reset_annotations()
            except Exception as e:
                messagebox.showerror("错误", f"无法加载图像: {str(e)}")
    
    def _reset_annotations(self):
        self.current_target_index = 0
        self.current_points = []
        self.all_annotations = []
        self.targets = []
        self.current_target_name = ""
        self.is_drawing = False
        self.finish_single_btn.config(state=tk.DISABLED)
        self.save_btn.config(state=tk.DISABLED)
        self.progress_label.config(text="")
        self.current_target_label.config(text="")
    
    def _display_image(self):
        if self.original_image is None:
            return
        
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            self.root.after(100, self._display_image)
            return
        
        img_width, img_height = self.original_image.size
        
        scale_x = canvas_width / img_width
        scale_y = canvas_height / img_height
        self.image_scale = min(scale_x, scale_y)
        
        new_width = int(img_width * self.image_scale)
        new_height = int(img_height * self.image_scale)
        
        self.display_image = self.original_image.copy()
        self.display_image = self.display_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        self.image_offset_x = (canvas_width - new_width) // 2
        self.image_offset_y = (canvas_height - new_height) // 2
        
        self._redraw_canvas()
    
    def _redraw_canvas(self):
        self.canvas.delete("all")
        
        if self.display_image is None:
            return
        
        self.tk_image = ImageTk.PhotoImage(self.display_image)
        self.canvas.create_image(
            self.image_offset_x, self.image_offset_y,
            anchor=tk.NW,
            image=self.tk_image
        )
        
        colors = ["red", "green", "blue", "yellow", "purple", "orange", "cyan", "magenta"]
        
        for i, annotation in enumerate(self.all_annotations):
            points = annotation["display_points"]
            color = colors[i % len(colors)]
            if len(points) >= 2:
                self.canvas.create_polygon(points, outline=color, fill="", width=2)
                self.canvas.create_text(
                    points[0] + 10, points[1] + 10,
                    text=annotation["name"],
                    fill=color,
                    font=("Arial", 10, "bold")
                )
        
        if len(self.current_points) >= 2:
            display_points = []
            for point in self.current_points:
                display_points.append(point[0])
                display_points.append(point[1])
            self.canvas.create_polygon(display_points, outline="red", fill="", width=2)
    
    def _set_target_count(self):
        try:
            count = int(self.target_count_var.get())
            if count < 1:
                raise ValueError("目标数必须大于0")
            self.target_count = count
            self._reset_annotations()
            self.status_label.config(text=f"状态: 已设置目标数为 {count}")
            messagebox.showinfo("成功", f"目标数已设置为: {count}")
        except ValueError as e:
            messagebox.showerror("错误", f"请输入有效的目标数: {str(e)}")
    
    def _start_annotation(self):
        if self.image_path is None:
            messagebox.showwarning("警告", "请先载入图像")
            return
        
        if self.target_count < 1:
            messagebox.showwarning("警告", "请先设置目标数")
            return
        
        self.current_target_index = 0
        self.all_annotations = []
        self.current_points = []
        self._start_next_target()
    
    def _start_next_target(self):
        if self.current_target_index >= self.target_count:
            self._all_targets_complete()
            return
        
        self.current_target_index += 1
        
        target_name = simpledialog.askstring(
            "设置目标名称",
            f"当前标注第 {self.current_target_index}/{self.target_count} 个目标\n\n请输入目标名称:",
            parent=self.root
        )
        
        if target_name is None or target_name.strip() == "":
            self.current_target_index -= 1
            return
        
        self.current_target_name = target_name.strip()
        self.current_points = []
        self.is_drawing = False
        self.finish_single_btn.config(state=tk.DISABLED)
        self.progress_label.config(text=f"进度: {self.current_target_index}/{self.target_count}")
        self.current_target_label.config(text=f"当前目标: {self.current_target_name}")
        self.status_label.config(text=f"状态: 正在标注第 {self.current_target_index} 个目标 - {self.current_target_name}")
        
        self._redraw_canvas()
    
    def _on_mouse_down(self, event):
        if self.current_target_index < 1 or self.current_target_index > self.target_count:
            return
        
        img_x, img_y = self._screen_to_image(event.x, event.y)
        if img_x is None:
            return
        
        self.is_drawing = True
        self.current_points = [(event.x, event.y)]
        self.finish_single_btn.config(state=tk.DISABLED)
    
    def _on_mouse_move(self, event):
        if not self.is_drawing:
            return
        
        img_x, img_y = self._screen_to_image(event.x, event.y)
        if img_x is None:
            return
        
        self.current_points.append((event.x, event.y))
        self._redraw_canvas()
        
        if len(self.current_points) >= 2:
            display_points = []
            for point in self.current_points:
                display_points.append(point[0])
                display_points.append(point[1])
            self.canvas.create_polygon(display_points, outline="red", fill="", width=2)
    
    def _on_mouse_up(self, event):
        if not self.is_drawing:
            return
        
        self.is_drawing = False
        
        if len(self.current_points) >= 3:
            first_point = self.current_points[0]
            last_point = self.current_points[-1]
            if first_point != last_point:
                self.current_points.append(first_point)
            
            self.finish_single_btn.config(state=tk.NORMAL)
            self.status_label.config(text=f"状态: {self.current_target_name} 绘制完成，点击'单次标注完成'确认")
        else:
            self.current_points = []
            messagebox.showwarning("警告", "绘制的点太少，请重新绘制目标区域")
        
        self._redraw_canvas()
    
    def _screen_to_image(self, screen_x, screen_y):
        if self.display_image is None:
            return None, None
        
        img_x = (screen_x - self.image_offset_x) / self.image_scale
        img_y = (screen_y - self.image_offset_y) / self.image_scale
        
        original_width, original_height = self.original_image.size
        if 0 <= img_x < original_width and 0 <= img_y < original_height:
            return img_x, img_y
        return None, None
    
    def _display_to_image(self, display_x, display_y):
        img_x = (display_x - self.image_offset_x) / self.image_scale
        img_y = (display_y - self.image_offset_y) / self.image_scale
        return int(round(img_x)), int(round(img_y))
    
    def _finish_single_annotation(self):
        if len(self.current_points) < 3:
            messagebox.showwarning("警告", "请先绘制目标区域")
            return
        
        original_points = []
        display_points = []
        for point in self.current_points:
            display_points.extend([point[0], point[1]])
            img_x, img_y = self._display_to_image(point[0], point[1])
            original_points.append((img_x, img_y))
        
        annotation = {
            "name": self.current_target_name,
            "display_points": display_points,
            "original_points": original_points
        }
        self.all_annotations.append(annotation)
        
        self.finish_single_btn.config(state=tk.DISABLED)
        self.current_points = []
        self._redraw_canvas()
        
        if self.current_target_index >= self.target_count:
            self._all_targets_complete()
        else:
            result = messagebox.askyesno("继续标注", f"目标 '{self.current_target_name}' 标注完成\n\n是否继续标注下一个目标?")
            if result:
                self._start_next_target()
    
    def _all_targets_complete(self):
        self.current_target_index = self.target_count
        self.progress_label.config(text=f"进度: {self.target_count}/{self.target_count} (已完成)")
        self.current_target_label.config(text="")
        self.status_label.config(text="状态: 所有目标标注完成，请保存结果")
        self.save_btn.config(state=tk.NORMAL)
        self.finish_single_btn.config(state=tk.DISABLED)
        
        messagebox.showinfo("标注完成", f"已完成 {self.target_count} 个目标的标注\n\n请点击'保存JSON'按钮保存标注结果")
    
    def _save_json(self):
        if len(self.all_annotations) == 0:
            messagebox.showwarning("警告", "没有标注数据可保存")
            return
        
        if self.image_path is None:
            messagebox.showwarning("警告", "没有图像路径")
            return
        
        target_groups = {}
        for annotation in self.all_annotations:
            name = annotation["name"]
            points = annotation["original_points"]
            
            point_set_str = "{" + ",".join([f"({x},{y})" for x, y in points]) + "}"
            
            if name in target_groups:
                target_groups[name].append(point_set_str)
            else:
                target_groups[name] = [point_set_str]
        
        json_records = []
        for name, point_sets in target_groups.items():
            record = {
                "imgPath": os.path.abspath(self.image_path),
                "obj": name,
                "pointSet": ",".join(point_sets)
            }
            json_records.append(record)
        
        save_path = filedialog.asksaveasfilename(
            title="保存标注结果",
            defaultextension=".json",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")]
        )
        
        if save_path:
            try:
                with open(save_path, "w", encoding="utf-8") as f:
                    json.dump(json_records, f, ensure_ascii=False, indent=2)
                
                self.status_label.config(text=f"状态: 已保存到 {os.path.basename(save_path)}")
                messagebox.showinfo("成功", f"标注结果已保存到:\n{save_path}")
            except Exception as e:
                messagebox.showerror("错误", f"保存失败: {str(e)}")
    
    def _on_window_resize(self, event):
        if self.original_image is not None:
            self._display_image()


def main():
    root = tk.Tk()
    app = ImageAnnotationTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()
