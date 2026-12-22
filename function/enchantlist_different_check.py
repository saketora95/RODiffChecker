import re

from function.item_name_lookup import EMPTY_LOOKUP, diff_lines

CREATE_PATTERN = re.compile(r'^Table\[(\d+)\] = CreateEnchantInfo\(')
TARGET_PATTERN = re.compile(r'AddTargetItem(?:_Duplicate)?\("([^"]+)"')

def read_file(input_file_path, encoding='utf-8'):
    enchant_file_lines = open(input_file_path, 'r', encoding=encoding).readlines()

    data_dict = {}
    current = None

    for line in enchant_file_lines:
        create_match = CREATE_PATTERN.match(line)
        if create_match:
            # 同一個 Table 編號可能重複出現 (例如 Table[160])，重複者加上序號以免互相覆蓋
            table_id = create_match.group(1)
            key = table_id
            count = 2
            while key in data_dict:
                key = f'{table_id} (第 {count} 組)'
                count += 1

            current = {
                'id': key,
                'target': [],
                'raw_text': ''
            }
            data_dict[key] = current

        if current is None:
            continue

        target_match = TARGET_PATTERN.search(line)
        if target_match and target_match.group(1) not in current['target']:
            current['target'].append(target_match.group(1))

        current['raw_text'] += line

    return data_dict

def format_targets(target_list, lookup):
    return ', '.join(lookup.format_aegis(target) for target in target_list)

def annotate(lines, lookup):
    return '\n'.join(lookup.annotate_line(line) for line in lines)

def compare_dict(old_data_dict, new_data_dict, result_path, encoding='utf-8', lookup=EMPTY_LOOKUP):
    write_file = open(result_path, 'w', encoding=encoding)

    for old_key in old_data_dict:
        if old_key not in new_data_dict:
            relation_equips = format_targets(old_data_dict[old_key]['target'], lookup)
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

            # 保留原本順序並去除重複
            target_list = list(dict.fromkeys(old_data_dict[new_key]['target'] + new_data_dict[new_key]['target']))
            relation_equips = format_targets(target_list, lookup)
            diff = diff_lines(old_data_dict[new_key]['raw_text'], new_data_dict[new_key]['raw_text'])

            write_file.write('# {} (內容變更)\n關聯裝備: {}\n{}\n\n----- ----- -----\n\n'.format(
                new_key,
                relation_equips,
                annotate(diff, lookup)
            ))
            print(f'    - 發現 [ 內容變更 ]: {new_key} ({relation_equips})')
            continue

        relation_equips = format_targets(new_data_dict[new_key]['target'], lookup)
        write_file.write('# {} (新增資料)\n關聯裝備: {}\n{}\n\n----- ----- -----\n\n'.format(
            new_key,
            relation_equips,
            annotate(new_data_dict[new_key]['raw_text'].splitlines(), lookup)
        ))
        print(f'    - 發現 [ 新增資料 ]: {new_key} ({relation_equips})')

    write_file.write('文件到此結束。')
    write_file.close()
    print(f'  生成比對結果: {result_path}')
