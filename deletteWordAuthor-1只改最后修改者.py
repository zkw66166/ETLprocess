import os
import sys
from docx import Document

def clear_last_modified_by(docx_path):
    doc = Document(docx_path)
    core_props = doc._part.package.core_properties
    core_props.last_modified_by = ""
##    core_props.modified = None
    doc.save(docx_path)

def batch_clear(dir_path):
    for root, _, files in os.walk(dir_path):
        for name in files:
            if name.lower().endswith(".docx") and not name.startswith("~$"):
                path = os.path.join(root, name)
                try:
                    clear_last_modified_by(path)
                    print(f"清理成功: {path}")
                except Exception as e:
                    print(f"清理失败: {path} -> {e}")

def main():
    if len(sys.argv) < 2:
        print("用法: python clean_last_modified.py <文件或目录路径>")
        print("示例: python clean_last_modified.py C:\\docs\\a.docx")
        print("示例: python clean_last_modified.py C:\\docs")
        sys.exit(1)

    target_path = sys.argv[1]

    if not os.path.exists(target_path):
        print(f"路径不存在: {target_path}")
        sys.exit(1)

    if os.path.isfile(target_path):
        if target_path.lower().endswith(".docx"):
            clear_last_modified_by(target_path)
            print(f"已清理: {target_path}")
        else:
            print("仅支持 .docx 文件。若是 .doc，请先转换为 .docx。")
            sys.exit(1)
    else:
        batch_clear(target_path)

if __name__ == "__main__":
    main()
