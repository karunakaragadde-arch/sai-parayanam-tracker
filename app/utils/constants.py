"""
Application constants
"""

# Sai Parayanam chapters
SAI_PARAYANAM_CHAPTERS = {
    1: "Chapter 1",
    2: "Chapter 2", 
    3: "Chapter 3",
    4: "Chapter 4",
    5: "Chapter 5",
    6: "Chapter 6",
    7: "Chapter 7",
    8: "Chapter 8",
    9: "Chapter 9",
    10: "Chapter 10",
    11: "Chapter 11",
    12: "Chapter 12",
    13: "Chapter 13",
    14: "Chapter 14",
    15: "Chapter 15",
    16: "Chapters 16 & 17",  # Combined chapter
    17: "Chapters 18 & 19",  # Combined chapter (mapped to 17 for assignment)
    18: "Chapter 20",
    19: "Chapter 21",
    20: "Chapter 22",
    21: "Chapter 23",
    22: "Chapter 24",
    23: "Chapter 25",
    24: "Chapter 26",
    25: "Chapter 27",
    26: "Chapter 28",
    27: "Chapter 29",
    28: "Chapter 30",
    29: "Chapter 31",
    30: "Chapter 32",
    31: "Chapter 33",
    32: "Chapter 34",
    33: "Chapter 35",
    34: "Chapter 36",
    35: "Chapter 37",
    36: "Chapter 38",
    37: "Chapter 39",
    38: "Chapter 40",
    39: "Chapter 41",
    40: "Chapter 42",
    41: "Chapters 43 & 44",  # Combined chapter
    42: "Chapter 45",
    43: "Chapter 46",
    44: "Chapter 47",
    45: "Chapter 48",
    46: "Chapter 49",
    47: "Chapter 50",
    48: "Chapter 51",
    49: "Chapter 52",
    50: "Chapter 53",
    51: "Chapter 54"
}

# Admin role types
ADMIN_ROLES = {
    'SYSTEM_SUPER_ADMIN': 'system_super_admin',
    'COMMUNITY_SUPER_ADMIN': 'community_super_admin', 
    'COMMUNITY_ADMIN': 'community_admin',
    'GROUP_ADMIN': 'group_admin'
}

# Reading cycle types
CYCLE_TYPES = {
    'DAILY': 'daily',
    'WEEKLY': 'weekly',
    'MONTHLY': 'monthly'
}

# Reading cycle statuses
CYCLE_STATUSES = {
    'PENDING': 'pending',
    'ACTIVE': 'active',
    'COMPLETED': 'completed',
    'OVERDUE': 'overdue'
}

# Group constraints
MAX_GROUPS_PER_USER = 3
MAX_GROUP_MEMBERS = 56
MIN_GROUP_MEMBERS = 53
ACTIVE_PARTICIPANTS_COUNT = 51
GROUP_ADMIN_COUNT = 5

# System constraints
SYSTEM_SUPER_ADMIN_COUNT = 25