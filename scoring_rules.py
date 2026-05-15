"""
scoring_rules.py

Modul scoring sederhana untuk aplikasi psikotes EPPS
(Edwards Personal Preference Schedule).

File ini dibuat agar mudah dipahami pemula:
- tanpa OOP / class
- hanya memakai json dan collections.defaultdict
- semua proses utama dipisah ke function biasa

Cara pakai singkat:

from scoring_rules import score_epps

answers = {
    1: "A",
    2: "B",
    ...
    225: "A"
}

result = score_epps(answers, "item_bank.json")
print(result)
"""

import json
from collections import defaultdict


# Urutan dimensi EPPS yang dipakai dalam sistem.
# Key ini adalah kode pendek yang akan muncul pada output skor.
DIMENSIONS = [
    "ach",  # Achievement
    "def",  # Deference
    "ord",  # Order
    "exh",  # Exhibition
    "aut",  # Autonomy
    "aff",  # Affiliation
    "int",  # Intraception
    "suc",  # Succorance
    "dom",  # Dominance
    "aba",  # Abasement
    "nur",  # Nurturance
    "cha",  # Change
    "end",  # Endurance
    "het",  # Heterosexual
    "agg",  # Aggression
]


# Field yang wajib ada pada setiap item di item_bank.json.
REQUIRED_FIELDS = [
    "id",
    "page",
    "a_text",
    "b_text",
    "need_a",
    "need_b",
    "row_need",
    "column_need",
    "dimension_a",
    "dimension_b",
    "pair_group",
    "consistency_role",
]


def load_item_bank(file_path="item_bank.json"):
    """
    Membaca file item_bank.json.

    Parameter:
        file_path (str): lokasi file JSON item bank.

    Return:
        list[dict]: daftar item EPPS.
    """
    with open(file_path, "r", encoding="utf-8") as file:
        item_bank = json.load(file)

    return item_bank


def validate_item_bank(item_bank):
    """
    Memvalidasi struktur dasar item_bank.

    Yang dicek:
    1. item_bank harus list
    2. jumlah item harus 225
    3. id harus lengkap dari 1 sampai 225
    4. semua field wajib harus ada
    5. dimension_a dan dimension_b harus valid
    6. pair_group harus muncul tepat 2 kali
    7. setiap pair_group harus punya role original dan mirror
    8. role original harus berada pada id yang lebih kecil

    Jika ada masalah, function akan menghentikan program dengan ValueError.
    """
    if not isinstance(item_bank, list):
        raise ValueError("item_bank harus berupa list JSON.")

    if len(item_bank) != 225:
        raise ValueError(f"Jumlah item harus 225, tetapi ditemukan {len(item_bank)} item.")

    ids = [item.get("id") for item in item_bank]

    if sorted(ids) != list(range(1, 226)):
        raise ValueError("ID item harus unik dan lengkap dari 1 sampai 225.")

    # Cek field dan dimensi pada setiap item.
    for item in item_bank:
        item_id = item.get("id")

        for field in REQUIRED_FIELDS:
            if field not in item:
                raise ValueError(f"Item {item_id} tidak memiliki field wajib: {field}")

        if item["dimension_a"] not in DIMENSIONS:
            raise ValueError(
                f"Item {item_id} memiliki dimension_a tidak valid: {item['dimension_a']}"
            )

        if item["dimension_b"] not in DIMENSIONS:
            raise ValueError(
                f"Item {item_id} memiliki dimension_b tidak valid: {item['dimension_b']}"
            )

        role = item["consistency_role"]
        if role not in [None, "original", "mirror"]:
            raise ValueError(
                f"Item {item_id} memiliki consistency_role tidak valid: {role}"
            )

    # Kelompokkan item berdasarkan pair_group.
    pair_groups = defaultdict(list)

    for item in item_bank:
        group = item["pair_group"]

        if group is not None:
            pair_groups[group].append(item)

    # EPPS memiliki 15 pasangan consistency.
    if len(pair_groups) != 15:
        raise ValueError(
            f"Jumlah pair_group harus 15, tetapi ditemukan {len(pair_groups)}."
        )

    # Validasi setiap pair_group.
    for group, items in pair_groups.items():
        if len(items) != 2:
            raise ValueError(
                f"{group} harus muncul tepat 2 kali, tetapi muncul {len(items)} kali."
            )

        roles = sorted([item["consistency_role"] for item in items])

        if roles != ["mirror", "original"]:
            raise ValueError(
                f"{group} harus memiliki 1 original dan 1 mirror, tetapi ditemukan: {roles}"
            )

        original_item = [item for item in items if item["consistency_role"] == "original"][0]
        mirror_item = [item for item in items if item["consistency_role"] == "mirror"][0]

        if original_item["id"] > mirror_item["id"]:
            raise ValueError(
                f"{group} tidak valid: original harus memiliki id lebih kecil dari mirror."
            )

    return True


def validate_answers(answers):
    """
    Memvalidasi jawaban user.

    Format jawaban yang benar:
        answers = {
            1: "A",
            2: "B",
            ...
            225: "A"
        }

    Yang dicek:
    1. answers harus dictionary
    2. jumlah jawaban harus 225
    3. id jawaban harus lengkap dari 1 sampai 225
    4. jawaban hanya boleh A atau B

    Return:
        dict: jawaban yang sudah dinormalisasi menjadi huruf besar.
    """
    if not isinstance(answers, dict):
        raise ValueError("answers harus berupa dictionary Python.")

    if len(answers) != 225:
        raise ValueError(f"Jumlah jawaban harus 225, tetapi ditemukan {len(answers)}.")

    # Ubah key menjadi integer untuk mencegah masalah jika key berasal dari JSON/string.
    normalized_answers = {}

    for key, value in answers.items():
        try:
            item_id = int(key)
        except (TypeError, ValueError):
            raise ValueError(f"ID jawaban tidak valid: {key}")

        if isinstance(value, str):
            answer = value.strip().upper()
        else:
            raise ValueError(f"Jawaban item {item_id} harus string 'A' atau 'B'.")

        if answer not in ["A", "B"]:
            raise ValueError(
                f"Jawaban item {item_id} tidak valid: {value}. Jawaban hanya boleh 'A' atau 'B'."
            )

        normalized_answers[item_id] = answer

    if sorted(normalized_answers.keys()) != list(range(1, 226)):
        raise ValueError("ID jawaban harus lengkap dari 1 sampai 225.")

    return normalized_answers


def get_selected_dimension(item, answer):
    """
    Mengambil dimensi yang dipilih user pada satu item.

    Jika answer = A, maka dimensi yang dipilih adalah dimension_a.
    Jika answer = B, maka dimensi yang dipilih adalah dimension_b.

    Return:
        str: kode dimensi, misalnya 'ach', 'def', 'ord'.
    """
    if answer == "A":
        return item["dimension_a"]

    if answer == "B":
        return item["dimension_b"]

    # Bagian ini hanya pengaman tambahan.
    raise ValueError("Jawaban hanya boleh 'A' atau 'B'.")


def get_selected_need(item, answer):
    """
    Mengambil need yang dipilih user pada satu item.

    Function ini dipakai untuk consistency checking berbasis need.
    Jika answer = A, maka need yang dipilih adalah need_a.
    Jika answer = B, maka need yang dipilih adalah need_b.

    Return:
        str: nama need, misalnya 'achievement', 'deference', 'order'.
    """
    if answer == "A":
        return item["need_a"]

    if answer == "B":
        return item["need_b"]

    # Bagian ini hanya pengaman tambahan.
    raise ValueError("Jawaban hanya boleh 'A' atau 'B'.")


def calculate_scores(item_bank, answers):
    """
    Menghitung skor seluruh dimensi EPPS.

    Aturan:
    - Jika user memilih A, skor dimension_a bertambah 1.
    - Jika user memilih B, skor dimension_b bertambah 1.

    Catatan:
    Function ini mengikuti permintaan sistem scoring digital berbasis pilihan A/B.
    Semua item dihitung selama user memberikan jawaban valid.
    """
    scores = {dimension: 0 for dimension in DIMENSIONS}

    # Buat lookup agar item mudah dicari berdasarkan id.
    item_lookup = {item["id"]: item for item in item_bank}

    for item_id in range(1, 226):
        item = item_lookup[item_id]
        answer = answers[item_id]

        selected_dimension = get_selected_dimension(item, answer)
        scores[selected_dimension] += 1

    return scores


def calculate_consistency(item_bank, answers):
    """
    Menghitung consistency score berdasarkan pair_group.

    Aturan:
    - Setiap pair_group berisi 2 item:
        1 original
        1 mirror
    - Tentukan need yang dipilih pada original dan mirror.
    - Jika need terpilih berbeda, maka inconsistency_count bertambah 1.
    - Jika need terpilih sama, maka pasangan dianggap konsisten.

    Return:
        dict: ringkasan consistency.
    """
    pair_groups = defaultdict(list)

    # Kelompokkan hanya item yang memiliki pair_group.
    for item in item_bank:
        group = item["pair_group"]

        if group is not None:
            pair_groups[group].append(item)

    inconsistency_count = 0
    pair_details = {}

    for group, items in sorted(pair_groups.items()):
        original_item = [item for item in items if item["consistency_role"] == "original"][0]
        mirror_item = [item for item in items if item["consistency_role"] == "mirror"][0]

        original_answer = answers[original_item["id"]]
        mirror_answer = answers[mirror_item["id"]]

        original_need = get_selected_need(original_item, original_answer)
        mirror_need = get_selected_need(mirror_item, mirror_answer)

        is_consistent = original_need == mirror_need

        if not is_consistent:
            inconsistency_count += 1

        # Detail ini berguna untuk debugging dan audit.
        pair_details[group] = {
            "original_id": original_item["id"],
            "mirror_id": mirror_item["id"],
            "original_answer": original_answer,
            "mirror_answer": mirror_answer,
            "original_need": original_need,
            "mirror_need": mirror_need,
            "is_consistent": is_consistent,
        }

    total_pairs = len(pair_groups)
    consistency_score = total_pairs - inconsistency_count

    return {
        "total_pairs": total_pairs,
        "inconsistency_count": inconsistency_count,
        "consistency_score": consistency_score,
        "pair_details": pair_details,
    }


def score_epps(answers, item_bank_path="item_bank.json"):
    """
    Function utama untuk menjalankan scoring EPPS.

    Langkah:
    1. Membaca item_bank.json
    2. Validasi item bank
    3. Validasi jawaban user
    4. Hitung skor dimensi
    5. Hitung consistency
    6. Kembalikan hasil dalam bentuk dictionary Python

    Parameter:
        answers (dict): jawaban user dalam format {1: "A", 2: "B", ...}
        item_bank_path (str): lokasi file item_bank.json

    Return:
        dict: hasil scoring EPPS.
    """
    item_bank = load_item_bank(item_bank_path)

    validate_item_bank(item_bank)
    normalized_answers = validate_answers(answers)

    scores = calculate_scores(item_bank, normalized_answers)
    consistency = calculate_consistency(item_bank, normalized_answers)

    return {
        "scores": scores,
        "consistency": consistency,
    }


# Bagian ini hanya contoh penggunaan.
# Tidak akan berjalan saat file di-import oleh app.py.
if __name__ == "__main__":
    # Contoh dummy: semua jawaban dipilih A.
    # Ini hanya untuk test cepat, bukan data asli peserta.
    dummy_answers = {item_id: "A" for item_id in range(1, 226)}

    try:
        result = score_epps(dummy_answers, "item_bank.json")
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except Exception as error:
        print("Terjadi error:")
        print(error)
