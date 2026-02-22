# queue_manager.py
"""
إدارة Queue - حفظ وتحميل البيانات بين Dispatcher و Performer
"""
import json
import os
from typing import List, Dict, Any

class QueueManager:
    """مدير الصف - لحفظ واسترجاع البيانات"""
    
    def __init__(self, queue_file: str = "queue_data.json"):
        """
        تهيئة مدير الصف
        Args:
            queue_file: مسار ملف حفظ البيانات
        """
        self.queue_file = queue_file
        self.items = []
        print(f"✓ تم تهيئة Queue Manager - الملف: {queue_file}")
    
    def add_item(self, item: Dict[str, Any]) -> None:
        """
        إضافة عنصر إلى Queue
        Args:
            item: البيانات المراد إضافتها
        """
        self.items.append(item)
        print(f"  → تمت إضافة: {item.get('Name', 'Unknown')} إلى Queue")
    
    def add_multiple_items(self, items: List[Dict[str, Any]]) -> None:
        """
        إضافة عدة عناصر دفعة واحدة
        Args:
            items: قائمة البيانات
        """
        self.items.extend(items)
        print(f"✓ تمت إضافة {len(items)} عنصر إلى Queue")
    
    def get_item(self) -> Dict[str, Any]:
        """
        استرجاع عنصر واحد من Queue
        Returns:
            العنصر المسترجع أو None إذا كان فارغاً
        """
        if self.items:
            item = self.items.pop(0)
            print(f"  → تم استرجاع: {item.get('Name', 'Unknown')}")
            return item
        return None
    
    def get_all_items(self) -> List[Dict[str, Any]]:
        """
        استرجاع كل العناصر
        Returns:
            قائمة بكل العناصر
        """
        return self.items.copy()
    
    def is_empty(self) -> bool:
        """
        التحقق من فراغ Queue
        Returns:
            True إذا كان فارغاً
        """
        return len(self.items) == 0
    
    def get_count(self) -> int:
        """
        الحصول على عدد العناصر
        Returns:
            عدد العناصر في Queue
        """
        return len(self.items)
    
    def save_to_file(self) -> bool:
        """
        حفظ Queue إلى ملف JSON
        Returns:
            True إذا نجح الحفظ
        """
        try:
            # إنشاء المجلد إذا لم يكن موجوداً
            directory = os.path.dirname(self.queue_file)
            if directory and not os.path.exists(directory):
                os.makedirs(directory)
            
            # حفظ البيانات
            with open(self.queue_file, 'w', encoding='utf-8') as f:
                json.dump(self.items, f, ensure_ascii=False, indent=2)
            
            print(f"✓ تم حفظ {len(self.items)} عنصر في الملف: {self.queue_file}")
            return True
        
        except Exception as e:
            print(f"✗ خطأ في حفظ الملف: {str(e)}")
            return False
    
    def load_from_file(self) -> int:
        """
        تحميل Queue من ملف JSON
        Returns:
            عدد العناصر المحملة
        """
        try:
            if not os.path.exists(self.queue_file):
                print(f"⚠ الملف غير موجود: {self.queue_file}")
                return 0
            
            with open(self.queue_file, 'r', encoding='utf-8') as f:
                self.items = json.load(f)
            
            print(f"✓ تم تحميل {len(self.items)} عنصر من الملف")
            return len(self.items)
        
        except Exception as e:
            print(f"✗ خطأ في تحميل الملف: {str(e)}")
            return 0
    
    def clear(self) -> None:
        """مسح كل العناصر من Queue"""
        self.items = []
        print("✓ تم مسح Queue")