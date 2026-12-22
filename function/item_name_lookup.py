import os
import re
import difflib

ITEM_ID_PATTERN = re.compile(r'^\[(\d+)\]')
DISPLAY_NAME_PATTERN = re.compile(r'(?<!un)identifiedDisplayName = "(.*?)", identifiedResourceName = "(.*?)"')
QUOTED_NAME_PATTERN = re.compile(r'"([A-Za-z0-9_\'\-\.]+)"')
MATERIAL_KEY_PATTERN = re.compile(r'(?:\["([^"]+)"\]|\b([A-Za-z_][\w]*))\s*=\s*\d+')


class ItemNameLookup:
    def __init__(self):
        self.id_to_name = {}        # '12345' → '中文名稱'
        self.res_to_ids = {}        # resource name (lower) → ['12345', ...]

    #region Load

    def load_iteminfo(self, lua_file_path, encoding='utf-8'):
        item_id = None
        for line in open(lua_file_path, 'r', encoding=encoding, errors='replace'):
            id_match = ITEM_ID_PATTERN.match(line)
            if id_match:
                item_id = id_match.group(1)

            if item_id is None or not line.startswith('u'):
                continue

            name_match = DISPLAY_NAME_PATTERN.search(line)
            if name_match:
                name = name_match.group(1).strip()
                self.id_to_name[item_id] = name
                self.res_to_ids.setdefault(name_match.group(2).lower(), []).append(item_id)
        print(f'  讀取道具名稱: {len(self.id_to_name)} 筆 ({os.path.basename(lua_file_path)})')

    #endregion

    #region Query

    def name_by_id(self, item_id):
        return self.id_to_name.get(str(item_id), '')

    def names_by_aegis(self, aegis_name):
        # 以 iteminfo 的 identifiedResourceName 比對（資源名稱常與 AegisName 相同），找不到則回傳空清單
        names = []
        for res_id in self.res_to_ids.get(aegis_name.lower(), []):
            if self.id_to_name[res_id] not in names:
                names.append(self.id_to_name[res_id])
        return names

    def format_aegis(self, aegis_name):
        names = self.names_by_aegis(aegis_name)
        if not names:
            return aegis_name
        return f'{aegis_name}({" / ".join(names)})'

    def format_id(self, item_id):
        name = self.name_by_id(item_id)
        return f'{item_id} {name}' if name else f'{item_id}'

    def annotate_line(self, line):
        '''在含有道具 AegisName 的行尾附上中文名稱'''
        # "AegisName" 形式，以及改造材料的 AegisName = 數量 / ["AegisName"] = 數量 形式
        found = QUOTED_NAME_PATTERN.findall(line)
        found += [quoted or bare for quoted, bare in MATERIAL_KEY_PATTERN.findall(line)]

        names = []
        for aegis_name in found:
            for name in self.names_by_aegis(aegis_name):
                if name not in names:
                    names.append(name)

        if not names:
            return line
        return f'{line}  // {"、".join(names)}'

    #endregion


EMPTY_LOOKUP = ItemNameLookup()


def build_lookup(iteminfo_lua_path):
    lookup = ItemNameLookup()
    if iteminfo_lua_path and os.path.exists(iteminfo_lua_path):
        lookup.load_iteminfo(iteminfo_lua_path)
    else:
        print('  找不到 iteminfo_new 的 .lua 檔案，輸出結果將不附上道具中文名稱。')
    return lookup


def diff_lines(old_text, new_text):
    '''逐行比對，同一段變更會先列出所有刪除行 (-)，再列出所有新增行 (+)'''
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    result = []
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == 'equal':
            result += ['  ' + line for line in old_lines[i1:i2]]
            continue
        result += ['- ' + line for line in old_lines[i1:i2]]
        result += ['+ ' + line for line in new_lines[j1:j2]]
    return result
