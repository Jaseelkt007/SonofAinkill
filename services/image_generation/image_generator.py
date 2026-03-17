import os 
import requests
import google.generativeai as genai
from dotenv import load_dotenv
from datetime import datetime
# spectial dictionary used to handle missing values with default value automatically ,unlike regular dict,
# it does n't raise error when accessing non existing key, instead it creates the key and assigns it a default value
from collections import defaultdict 
import time

load_dotenv()

GEMINI_API_KEY=os.getenv("GEMINI_API_KEY")
STABILITY_API_KEY_1=os.getenv("STABILITY_API_KEY_1")
STABILITY_API_KEY_2=os.getenv("STABILITY_API_KEY_2")
STABILITY_API_KEY_3=os.getenv("STABILITY_API_KEY_3")
STABILITY_API_KEY_4=os.getenv("STABILITY_API_KEY_4")
STABILITY_API_KEY_5=os.getenv("STABILITY_API_KEY_5")
STABILITY_API_KEY_6=os.getenv("STABILITY_API_KEY_6")
STABILITY_API_KEY_7=os.getenv("STABILITY_API_KEY_7")
STABILITY_API_KEY_8=os.getenv("STABILITY_API_KEY_8")
STABILITY_API_KEY_9=os.getenv("STABILITY_API_KEY_9")
HUGGINGFACE_API_KEY=os.getenv("HUGGINGFACE_API_KEY")

STABILITY_API_KEY = {
    idx : key for idx, key in {
        1: STABILITY_API_KEY_1,
    2: STABILITY_API_KEY_2,
    3: STABILITY_API_KEY_3,
    4: STABILITY_API_KEY_4,
    5: STABILITY_API_KEY_5,
    6: STABILITY_API_KEY_6,
    7: STABILITY_API_KEY_7,
    8: STABILITY_API_KEY_8,
    9: STABILITY_API_KEY_9
    }.items() if key is not None # Include only keys that are set
}


MAX_RETRIES = 2
# Configure Gemini
genai.configure(api_key=GEMINI_API_KEY)

# specialdictionary for user control for image generation , runs once when this file is imported to main.py
image_usage = defaultdict(lambda: {"count": 0 , "last_used": None}) # Nested dictionary for each user 
''' example usage: 
    {
    user_1: {
        "count": 1,
        "last_used": datetime_object_for_user_1
    },
    user_2: {
        "count": 1,
        "last_used": datetime_object_for_user_2
    and new users are added ...
}
'''

# use gemini to convert the user input to a good image prompt
def refine_prompt(user_query):
    prompt = f"""
You are a helpful and safe prompt-engineering assistant for an AI image generation system.

🎯 Your job is to take a user's raw input and return a well-crafted image generation prompt.

🧠 Decide between two prompt styles:
---

1. **Short Prompt** (1–3 words): Generate an **emoji-style image prompt**:
   - Style: cartoon-style emoji
   - Subject: centered
   - Background: white
   - Size: 512x512
   - No text in image
   - Simple, colorful, and expressive

2. **Long Prompt** (descriptive phrases or sentences): Generate a **wallpaper-style image prompt**:
   - Style: realistic, cinematic, or artistic
   - Subject: rich in visual detail and context
   - Add environment, lighting, colors, perspective, mood, and camera angle
   - Size: 1920x1080
   - Can include art style like digital painting, 3D, hyperrealism, etc.
   - Avoid clutter; focus on composition and immersive feel

🚫 SAFETY RULE:
If the input contains explicit, sexual, violent, hateful, or otherwise unsafe content:
→ Respond only with: ❌ Inappropriate content. Cannot generate image.

---

Input: "{user_query}"

Output:
"""
    try:
        model = genai.GenerativeModel(model_name='gemini-2.0-flash')
        response = model.generate_content(prompt)
        return response.text.strip().strip('"') # first remove white space from both ends of the string, then specifically remove any double quotes chara from both ends
    except Exception as e:
        print("Error try again later:",e)
        return None
    
# Use this generate image using stabiltiy AI and hugging face model(Stable diffusion)
def generate_image(final_prompt):
    for api_key in STABILITY_API_KEY.values():
        url = "https://api.stability.ai/v2beta/stable-image/generate/core"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "image/*" # accept any image format , including PNG
        }
        files = {
                "prompt": (None, final_prompt),
                "model": (None, "stable-diffusion-xl-lightning"),
                "output_format": (None, "png"),
                "aspect_ratio": (None, "1:1")
            }
        try:
            response = requests.post(url, headers=headers, files=files)
        except Exception as e:
            print(f"Exception encountered for API: {e}")
            continue # skip rest of the code , and move to next iteration

        if response.status_code == 200:
            return response.content # this is the raw image like PNG or JPEG etc, Image generated successfully
        print("Checking the Next API")

    print("⚠️ Stability AI failed, switching to Hugging Face model...")

    # -- Try using Hugging face stability ai model
    hf_url = "https://router.huggingface.co/hf-inference/models/stabilityai/stable-diffusion-xl-base-1.0"
    hf_headers = {"Authorization": f"Bearer {HUGGINGFACE_API_KEY}" ,
                  "Content-Type": "application/json"}
    hf_payload = {"inputs": final_prompt}
    for attempt in range(MAX_RETRIES):
        try:        
            hf_response = requests.post(hf_url,headers=hf_headers,json=hf_payload)

            if hf_response.status_code == 200 and hf_response.headers.get("content-type", "").startswith("image/"):
                return hf_response.content
            elif hf_response.status_code == 503:
                print(f"⏳ Hugging Face model waking up... retrying ({attempt + 1}/{MAX_RETRIES})")
                time.sleep(5)  # wait 5 seconds before retrying
            else:
                print("❌ Hugging Face generation also failed:", hf_response.text)
                return None
        except Exception as e:
            print("❌ Hugging Face exception:", e)
            return None
    return None # if all tries failed
    

def can_generate_image(user_id,user_rank):
    # Only allow images to generated if they are above bronze 2
    allowed_rank = [
        "Bronze 2","Bronze 3", "Silver 1", "Silver 2", "Silver 3",
        "Gold 1", "Gold 2", "Gold 3", "Platinum 1", "Platinum 2", "Platinum 3",
        "Diamond 1", "Diamond 2", "Diamond 3", "Master", "Apex Predator"
    ]

    # if user_rank not in allowed_rank:
    #     return False , "🔒 Only users ranked above **Bronze 2** can use generation feature, Rank Up to next level to use this."
    
    # Reset count if its new day
    now = datetime.utcnow().date() # return utc date without time info (eg: 2025-01-14)
    record = image_usage[user_id] # create new key for defaultdict or gets existing record
    if record["last_used"] != now: # check the date
        record["last_used"] = now
        record["count"] =0 # reset for daily usage

    # Base daily limit
    base_limit= 3
    bonus_limit = 2 if user_rank in allowed_rank else 0
    total_limit = base_limit + bonus_limit

    if record["count"] >=total_limit:
        return False, f"⚠️ You've reached your daily limit of {total_limit} generations, (  Rank up to get more!)"
    
    record["count"]+=1
    print("default dict for the user is : ", image_usage)
    print(f"🧠 Current (record) usage for {user_id}: {record}")  # Debug output
    return True, None

