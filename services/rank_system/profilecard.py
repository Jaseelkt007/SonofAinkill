# Profile card generated for Discordbot rank system
from PIL import Image, ImageDraw, ImageFont
import requests
from io import BytesIO
import os
from PIL import ImageFilter
from services.rank_system.xp_system import thresholds

# Utility to get rank color based on name
def get_rank_color(rank_name):
    if "bronze" in rank_name.lower(): return (205, 127, 50)
    if "silver" in rank_name.lower(): return (192, 192, 192)
    if "gold" in rank_name.lower(): return (255, 215, 0)
    if "platinum" in rank_name.lower(): return (0, 191, 255)
    if "diamond" in rank_name.lower(): return (0, 255, 255)
    if "master" in rank_name.lower(): return (186, 85, 211)
    if "apex" in rank_name.lower(): return (255, 69, 0)
    return (255, 255, 255)

def get_start_xp_for_rank(xp):
    for i in range(len(thresholds) - 1, -1, -1):
        if xp >= thresholds[i][0]:
            return thresholds[i][0]
    return 0

def generate_profile_card(username, xp, next_xp, rank_name, avatar_url = None, badge_image_url = None):

    # Background shape
    width , height =  600,200
    card = Image.new("RGBA", (width,height),(24,26,27,255))
    rank_base = rank_name.split()[0].lower()
    try:
        if rank_base == "silver":
            background = Image.open("assets/background_card_1.png").resize((width, height)).convert("RGBA")
        elif rank_base == "gold":
            background = Image.open("assets/background_card_2.png").resize((width, height)).convert("RGBA")
        elif rank_base == "platinum":
            background = Image.open("assets/background_card_3.png").resize((width, height)).convert("RGBA")  
        elif rank_base == "diamond":
            background = Image.open("assets/background_card_4.png").resize((width, height)).convert("RGBA")
        elif rank_base == "master" and rank_name.lower() != "master 3":
            background = Image.open("assets/background_card_5.png").resize((width, height)).convert("RGBA")
        elif rank_name.lower() == "master 3":
            background = Image.open("assets/background_card_6.png").resize((width, height)).convert("RGBA")
        elif rank_base == "apex":
            background = Image.open("assets/background_card_7.png").resize((width, height)).convert("RGBA")
        else:
            background = Image.open("assets/background_card.png").resize((width, height)).convert("RGBA")
        card.paste(background, (0, 0))
    except Exception as e:
        print(f"⚠️ Could not load background image: {e}")

        # Fallback: use gradient background
        fallback_bg = Image.new("RGBA", (width, height))
        bg_draw = ImageDraw.Draw(fallback_bg)
        for y in range(height):
            r = int(24 + 40 * (y / height))
            g = int(26 + 30 * (y / height))
            b = int(60 + 20 * (y / height))
            bg_draw.line([(0, y), (width, y)], fill=(r, g, b))
        card.paste(fallback_bg, (0, 0))

    draw = ImageDraw.Draw(card)

        # --- Cyberpunk-themed neon border ---
    border_thickness = 4

    def draw_neon_border(draw_obj, color1, color2, width, height, thickness):
        # Top border
        draw_obj.rectangle([(0, 0), (width, thickness)], fill=color1)
        # Bottom border
        draw_obj.rectangle([(0, height - thickness), (width, height)], fill=color2)
        # Left border
        draw_obj.rectangle([(0, 0), (thickness, height)], fill=color1)
        # Right border
        draw_obj.rectangle([(width - thickness, 0), (width, height)], fill=color2)

        # Optional: Glow effect layer (faint outer neon aura)
        glow_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow_layer)
        glow_draw.rectangle([(0, 0), (width, height)], outline=color1, width=thickness)
        glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=6))
        card.alpha_composite(glow_layer)

    # Use vibrant cyberpunk colors
    neon_purple = (199, 21, 133, 255)
    neon_cyan = (0, 255, 255, 255)
    #draw_neon_border(draw, neon_purple, neon_cyan, width, height, border_thickness)

    # Load user avatar 
    avatar_size = 96
    avatar = Image.new("RGBA", (avatar_size,avatar_size),(0,0,0,0))
    try:
        if avatar_url:
            response = requests.get(avatar_url) # download image from URL
            avatar = Image.open(BytesIO(response.content)).convert("RGBA") # .content fetch rawimage(byte), wraps into file like object for PIL
            avatar = avatar.resize((avatar_size,avatar_size))
    except:
        print("⚠️ Could not fetch avatar, using blank.")

    # Avatar with glow
    mask = Image.new("L", (avatar_size, avatar_size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, avatar_size, avatar_size), fill=255)

    glow = Image.new("RGBA", (avatar_size + 20, avatar_size + 20), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    glow_draw.ellipse((0, 0, avatar_size + 20, avatar_size + 20), fill=(114, 137, 218, 20))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=2))

    # Combine
    card.paste(glow, (30 - 10, 52 - 10), glow)
    card.paste(avatar, (30, 52), mask)

    # Draw username and rank name
    try:
        font_path_bold = "assets/fonts/OpenSans-Bold.ttf"
        font_path_small = "assets/fonts/OpenSans-SemiBold.ttf"
        font_bold = ImageFont.truetype(font_path_bold, 19)
        font_small = ImageFont.truetype(font_path_small, 17)
    except:
        font_bold = ImageFont.load_default()
        font_small = ImageFont.load_default()

    # Name & Rank
    draw.text((140, 40), username, font=font_bold, fill=(255, 255, 255))
    draw.text((140, 70), f"Rank: {rank_name}", font=font_small, fill=get_rank_color(rank_name))

    # Calculate XP boundaries for current level
    bar_x, bar_y, bar_w, bar_h = 140, 110, 400, 20
    radius = 7
    start_xp = get_start_xp_for_rank(xp)
    xp_in_level = xp - start_xp
    xp_need = next_xp - start_xp
    
    # Handle max rank (Apex Predator) - show full progress bar
    if xp_need <= 0:
        progress = bar_w
    else:
        progress = int(bar_w * min(xp_in_level / xp_need, 1.0))

    def lerp_color(c1, c2, t):
        return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))

    # Gradient colors from left to right (blue -> purple -> gold) for progress bar
    if rank_base == "silver":
        color_stops = [(0.0, (192, 192, 192)), (1.0, (100, 149, 237))] # silver to light blue
    elif rank_base == "gold":
        color_stops = [(0.0, (255, 215, 0)), (1.0, (255, 140, 0))]  # gold to orange
    elif rank_base == "platinum":
        color_stops = [(0.0, (0, 191, 255)), (1.0, (224, 255, 255))]  # aqua hues
    elif rank_base == "diamond":
        color_stops = [(0.0, (0, 255, 255)), (1.0, (135, 206, 250))]  # icy blue
    elif rank_base == "master" or rank_base == "apex":
        color_stops = [(0.0, (255, 69, 0)), (1.0, (139, 0, 0))]  # red glow
    else:
        color_stops = [
            (0.0, (114, 137, 218)),  # blue
            (0.5, (186, 85, 211)),   # purple
            (1.0, (255, 215, 0)),    # gold
        ]

    # Create gradient image for progress part
    progress_bar = Image.new("RGBA", (progress, bar_h), (0, 0, 0, 0))
    for x in range(progress):
        # Get relative position in the bar
        t = x / bar_w

        # Interpolate between color stops
        for i in range(len(color_stops) - 1):
            t0, c0 = color_stops[i]
            t1, c1 = color_stops[i + 1]
            if t0 <= t <= t1:
                local_t = (t - t0) / (t1 - t0)
                pixel_color = lerp_color(c0, c1, local_t)
                break
        for y in range(bar_h):
            progress_bar.putpixel((x, y), pixel_color + (255,))  # full alpha

    # Paste background bar
    draw.rounded_rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + bar_h], radius, fill=(30, 30, 35))
    card.paste(progress_bar, (bar_x, bar_y), progress_bar) # Paste the gradient progress bar
    # Draw XP text
    draw.text((bar_x, bar_y - 20), f"XP: {xp} / {next_xp}", font=font_small, fill=(200, 200, 200))

    # add a glow effect : 
    glow_overlay = Image.new("RGBA",(progress, bar_h), (255,255,255,30)) # mode of image, size - width , height., fill color
    glow_overlay = glow_overlay.filter(ImageFilter.GaussianBlur(radius=3)) # apply guassian kernal for bluring, -> low pass filter to filter out high frequences to simulatate blur effect --> just theory for reminding
    card.paste(glow_overlay,(bar_x, bar_y),glow_overlay) # 1st image to be pasted, position x and y from top left corner, mask 
        

    # Load the Rank badge from emojies
    try:
        if badge_image_url:
            badge_size = 64
            response_badge = requests.get(badge_image_url)
            badge = Image.open(BytesIO(response_badge.content)).convert("RGBA")
            badge = badge.resize((badge_size, badge_size), resample=Image.Resampling.LANCZOS)

            # Calculate badge position
            badge_size = 64
            badge_x, badge_y = width - 80, 30

            # Create a tight glow behind badge
            glow_padding = 1
            glow_size = badge_size + glow_padding * 2
            glow = Image.new("RGBA", (glow_size, glow_size), (0, 0, 0, 0))
            glow_draw = ImageDraw.Draw(glow)

            # Glow color with alpha
            glow_color = get_rank_color(rank_name) + (100,)
            glow_draw.ellipse((0, 0, glow_size, glow_size), fill=(114, 137, 218, 20))

            # Apply blur to soften the glow
            glow = glow.filter(ImageFilter.GaussianBlur(radius=2))

            # Paste glow behind badge
            card.paste(glow, (badge_x - glow_padding, badge_y - glow_padding), glow)

            # Paste badge on top
            card.paste(badge, (badge_x, badge_y), badge)

    except Exception as e:
        print(f"⚠️ Could not load rank badge: {e}")
   
    # Save to in-memory file (not disk)
    buffer = BytesIO() # create an empty in-memory file
    card.save(buffer, format="PNG") # save PIL image to this file
    buffer.seek(0) # # Resets the pointer to the start of the "file"
    # Moves the buffer's "read position" back to the start (so Discord can read it from the beginning).
    
    return buffer # Returns the in-memory file object
