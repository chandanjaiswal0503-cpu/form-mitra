import re

def extract_slots(text: str) -> dict:
    q=text.casefold(); slots={}
    states={"Karnataka":["karnataka","ಕರ್ನಾಟಕ","ಕರ್ನಾಟಕದಲ್ಲಿ"],"Tamil Nadu":["tamil nadu","தமிழ்நாடு"],"Telangana":["telangana","తెలంగాణ"],"Maharashtra":["maharashtra","महाराष्ट्र","ಮಹಾರಾಷ್ಟ್ರ"],"Kerala":["kerala","കേരളം"],"Andhra Pradesh":["andhra pradesh","आंध्र प्रदेश","ఆంధ్రప్రదేశ్"],"Arunachal Pradesh":["arunachal pradesh"],"Assam":["assam","असम"],"Bihar":["bihar","बिहार"],"Chhattisgarh":["chhattisgarh"],"Goa":["goa"],"Gujarat":["gujarat","गुजरात"],"Haryana":["haryana"],"Himachal Pradesh":["himachal pradesh"],"Jharkhand":["jharkhand"],"Madhya Pradesh":["madhya pradesh"],"Manipur":["manipur"],"Meghalaya":["meghalaya"],"Mizoram":["mizoram"],"Nagaland":["nagaland"],"Odisha":["odisha","orissa"],"Punjab":["punjab","पंजाब"],"Rajasthan":["rajasthan","राजस्थान"],"Sikkim":["sikkim"],"Tripura":["tripura"],"Uttar Pradesh":["uttar pradesh","उत्तर प्रदेश"],"Uttarakhand":["uttarakhand"],"West Bengal":["west bengal","पश्चिम बंगाल"],"Delhi":["delhi","दिल्ली"]}
    for state,terms in states.items():
        if any(t.casefold() in q for t in terms): slots["state"]=state; break
    if re.search(r"\b(new|naya|nayi|ಹೊಸ|புதிய|కొత్త)\b",q): slots["request_type"]="new"
    elif re.search(r"\b(correct|correction|update|change|sudhar|badalna|ತಿದ್ದುಪಡಿ|திருத்தம்|మార్పు)\b",q): slots["request_type"]="correction"
    if re.search(r"\b(member|add member|jod|जोड़|सदस्य|ಸದಸ್ಯ|உறுப்பினர்|సభ్యుడు)\b",q): slots["request_type"]="add_member"
    if re.search(r"\b(mobile|फोन|मोबाइल|ಮೊಬೈಲ್|கைபேசி|மொபைல்|మొబైல்)\b",q): slots["update_type"]="mobile"
    elif re.search(r"\b(address|पता|पते|ವಿಳಾಸ|முகவரி|చిరునామా)\b",q): slots["update_type"]="address"
    if re.search(r"\b(widow|विधवा|ವಿಧವಾ|விதவை|వితంతు)\b",q): slots["pension_type"]="widow"
    elif re.search(r"\b(old age|elderly|वृद्ध|ವೃದ್ಧಾಪ್ಯ|முதியோர்|వృద్ధాప్య)\b",q): slots["pension_type"]="old_age"
    if re.search(r"\b(scholarship|छात्रवृत्ति|ವಿದ್ಯಾರ್ಥಿವೇತನ)\b",q): slots["purpose"]="scholarship"
    return slots
