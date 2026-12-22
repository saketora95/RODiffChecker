import re

from function.item_name_lookup import EMPTY_LOOKUP, diff_lines

# 只比對「一個 tab + [數字]」的資料起始行，避免誤判材料行 (例如 ["Armor_Stone_1"] = 150)
ENTRY_PATTERN = re.compile(r'^\t\[(\d+)\] = \{')
BASE_PATTERN = re.compile(r'^\t\tBaseItem = "([^"]*)"')
RESULT_PATTERN = re.compile(r'^\t\tResultItem = "([^"]*)"')

def read_file(input_file_path, encoding='utf-8'):
    reform_file_lines = open(input_file_path, 'r', encoding=encoding).readlines()

    data_dict = {}
    current = None

    for line in reform_file_lines:
        if line.startswith('ReformItemList'):
            break

        entry_match = ENTRY_PATTERN.match(line)
        if entry_match:
            current = {
                'id': entry_match.group(1),
                'base': '',
                'result': '',
                'raw_text': ''
            }
            data_dict[current['id']] = current

        if current is None:
            continue

        # ReformInfo 結尾的 } 不屬於任何一筆資料
        if line.startswith('}'):
            current = None
            continue

        base_match = BASE_PATTERN.match(line)
        if base_match:
            current['base'] = base_match.group(1)

        result_match = RESULT_PATTERN.match(line)
        if result_match:
            current['result'] = result_match.group(1)

        current['raw_text'] += line

    return data_dict

def format_relation(data, lookup):
    return f'{lookup.format_aegis(data["base"])} → {lookup.format_aegis(data["result"])}'

def annotate(lines, lookup):
    return '\n'.join(lookup.annotate_line(line) for line in lines)

def compare_dict(old_data_dict, new_data_dict, result_path, encoding='utf-8', lookup=EMPTY_LOOKUP):
    write_file = open(result_path, 'w', encoding=encoding)

    for old_key in old_data_dict:
        if old_key not in new_data_dict:
            relation_equips = format_relation(old_data_dict[old_key], lookup)
            write_file.write('# {} (資料移除)\n關聯裝備: {}\n{}\n\n----- ----- -----\n\n'.format(
                old_key,
                relation_equips,
                annotate(old_data_dict[old_key]['raw_text'].splitlines(), lookup)
            ))
            print(f'    - 發現 [ 資料移除 ]: {old_key} ({relation_equips})')

    for new_key in new_data_dict:
        if new_key in old_data_dict:
            if old_data_dict[new_key] == new_data_dict[new_key]:
                continue

            old_relation = format_relation(old_data_dict[new_key], lookup)
            new_relation = format_relation(new_data_dict[new_key], lookup)
            relation_equips = old_relation if old_relation == new_relation else f'({old_relation}) 與 ({new_relation})'
            diff = diff_lines(old_data_dict[new_key]['raw_text'], new_data_dict[new_key]['raw_text'])

            write_file.write('# {} (內容變更)\n關聯裝備: {}\n{}\n\n----- ----- -----\n\n'.format(
                new_key,
                relation_equips,
                annotate(diff, lookup)
            ))
            print(f'    - 發現 [ 內容變更 ]: {new_key} ({relation_equips})')
            continue

        relation_equips = format_relation(new_data_dict[new_key], lookup)
        write_file.write('# {} (新增資料)\n關聯裝備: {}\n{}\n\n----- ----- -----\n\n'.format(
            new_key,
            relation_equips,
            annotate(new_data_dict[new_key]['raw_text'].splitlines(), lookup)
        ))
        print(f'    - 發現 [ 新增資料 ]: {new_key} ({relation_equips})')

    write_file.write('文件到此結束。')
    write_file.close()
    print(f'  生成比對結果: {result_path}')
