import re

from function.item_name_lookup import EMPTY_LOOKUP, diff_lines

ENTRY_PATTERN = re.compile(r'^\t\[(\d+)\] = ')
COMBI_ITEM_PATTERN = re.compile(r'^\t\tItem = \{([^}]*)\}', re.MULTILINE)

# 要比對的區塊: 區塊名稱 → 資料 key 的前綴
SECTION_PREFIX = {
    'Item': '',
    'Combiitem': 'Combiitem ',
}

def read_file(input_file_path, encoding='utf-8'):
    prop_file_lines = open(input_file_path, 'r', encoding=encoding).readlines()

    data_dict = {}
    prefix = None
    item_key = None
    for line in prop_file_lines:
        # 區塊開頭 (例如 Item = {、Combiitem = {、SkillGroup = {)
        if not line.startswith(('\t', '}')) and line.rstrip().endswith('= {'):
            prefix = SECTION_PREFIX.get(line.split('=')[0].strip())
            item_key = None
            continue

        # 區塊結尾，或不需要比對的區塊
        if prefix is None or line.startswith('}'):
            item_key = None
            continue

        entry_match = ENTRY_PATTERN.match(line)
        if entry_match:
            item_key = prefix + entry_match.group(1)
            data_dict[item_key] = ''

        if item_key is not None:
            data_dict[item_key] += line
    return data_dict

def format_title(key, lookup):
    if key.startswith('Combiitem '):
        return f'[組合效果] {key[len("Combiitem "):]}'
    return lookup.format_id(key)

def format_relation(key, texts, lookup):
    '''組合效果附上組合內的道具名稱'''
    if not key.startswith('Combiitem '):
        return ''

    item_ids = []
    for text in texts:
        for match in COMBI_ITEM_PATTERN.finditer(text):
            for item_id in re.findall(r'\d+', match.group(1)):
                if item_id not in item_ids:
                    item_ids.append(item_id)
    return '組合道具: {}\n'.format(', '.join(lookup.format_id(item_id) for item_id in item_ids))

def compare_dict(old_data_dict, new_data_dict, result_path, lookup=EMPTY_LOOKUP):
    write_file = open(result_path, 'w', encoding='utf-8')

    for old_key in old_data_dict:
        if old_key not in new_data_dict:
            title = format_title(old_key, lookup)
            relation = format_relation(old_key, [old_data_dict[old_key]], lookup)
            write_file.write(f'# {title} (資料移除)\n{relation}{old_data_dict[old_key]}\n\n----- ----- -----\n\n')
            print(f'    - 發現 [ 資料移除 ]: {title}')

    for new_key in new_data_dict:
        if new_key in old_data_dict:
            if old_data_dict[new_key] == new_data_dict[new_key]:
                continue

            title = format_title(new_key, lookup)
            relation = format_relation(new_key, [old_data_dict[new_key], new_data_dict[new_key]], lookup)
            diff = diff_lines(old_data_dict[new_key], new_data_dict[new_key])

            write_file.write('# {} (內容變更)\n{}{}\n\n----- ----- -----\n\n'.format(
                title,
                relation,
                '\n'.join(diff)
            ))
            print(f'    - 發現 [ 內容變更 ]: {title}')
            continue

        title = format_title(new_key, lookup)
        relation = format_relation(new_key, [new_data_dict[new_key]], lookup)
        write_file.write(f'# {title} (新增資料)\n{relation}{new_data_dict[new_key]}\n\n----- ----- -----\n\n')
        print(f'    - 發現 [ 新增資料 ]: {title}')

    write_file.write('文件到此結束。')
    write_file.close()
    print(f'  生成比對結果: {result_path}')
