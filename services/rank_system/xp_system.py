import time

cooldowns = {} # user_id -> last message time

# Custom XP thresholds for each rank
thresholds = [
    (0, "Bronze 1"),
    (100, "Bronze 2"),
    (200, "Bronze 3"),
    # Silver ranks
    (400, "Silver 1"),
    (600, "Silver 2"),
    (800, "Silver 3"),
    # Gold ranks
    (1500, "Gold 1"),
    (2000, "Gold 2"),
    (2500, "Gold 3"),
    (3500, "Platinum 1"),
    (5000, "Platinum 2"),
    (7000, "Platinum 3"),
    (8000, "Diamond 1"),
    (9000, "Diamond 2"),
    (10000, "Diamond 3"),   # +1200
    (11000, "Master 1"),    # +1800
    (12300, "Master 2"),   # +1800
    (15100, "Master 3"),   # +1800
    (17000, "Apex Predator")  # +1800
]

def can_gain_xp(user_id , cooldown_seconds = 60 ):
    now = time.time()
    if user_id in cooldowns: # check if user is already in the dictionary
        if now - cooldowns[user_id] < cooldown_seconds:
            return False # still in cooldown
    cooldowns[user_id] = now
    return True


def get_rank_from_xp(xp):
    # Get the highest rank that the XP qualifies for
    for i in range(len(thresholds) - 1, -1, -1):
        if xp >= thresholds[i][0]:
            return thresholds[i][1]
    return "Bronze 1"  # default fallback

def get_next_xp_threshold(xp):
    for i in range(len(thresholds)):
        if xp < thresholds[i][0]:
            return thresholds[i][0]
    return thresholds[-1][0]  # already maxed out