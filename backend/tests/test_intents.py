import pytest
from backend.intents import match_intent

CASES={
"ration_card":["mujhe ration card banwana hai","naya ration card chahiye","ration card me member add karna hai","ration card correction kaise hoga","राशन कार्ड बनवाना है","मुझे नया राशन कार्ड चाहिए","राशन कार्ड में नाम जोड़ना है","ರೇಷನ್ ಕಾರ್ಡ್ ಬೇಕು","ಪಡಿತರ ಚೀಟಿ ಮಾಡಿಸಬೇಕು"],
"aadhaar_update":["aadhaar update karwana hai","aadhar me mobile number badalna hai","aadhaar address change","आधार में पता बदलना है","मोबाइल नंबर आधार में अपडेट","आधार सुधार कहाँ होगा","ಆಧಾರ್ ಮೊಬೈಲ್ ನಂಬರ್ ಅಪ್ಡೇಟ್","ಆಧಾರ್ ವಿಳಾಸ ಬದಲಾವಣೆ"],
"income_certificate":["income certificate kaise banta hai","mujhe income certificate chahiye","income proof certificate apply","आय प्रमाण पत्र बनवाना है","आय सर्टिफिकेट कैसे मिलेगा","ಉ ಆದಾಯ ಪ್ರಮಾಣ ಪತ್ರ ಬೇಕು","ಆದಾಯ ಪ್ರಮಾಣ ಪತ್ರ ಮಾಡಿಸಬೇಕು","income certificate scholarship ke liye"],
"caste_certificate":["caste certificate apply karna hai","जाति प्रमाण पत्र चाहिए","caste proof kaise milega","ಜಾತಿ ಪ್ರಮಾಣ ಪತ್ರ ಬೇಕು","ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ"],
"residence_certificate":["domicile certificate chahiye","residence certificate kaise milega","nivas praman banana hai","निवास प्रमाण पत्र","ನಿವಾಸ ಪ್ರಮಾಣ ಪತ್ರ ಬೇಕು"],
"birth_certificate":["birth certificate kaise milega","janam praman patra chahiye","जन्म प्रमाण पत्र बनवाना है","ಜನನ ಪ್ರಮಾಣ ಪತ್ರ ಬೇಕು","birth registration"],
"social_pension":["old age pension kaise milegi","widow pension apply","वृद्धावस्था पेंशन चाहिए","विधवा पेंशन कैसे मिलेगी","ವಿಧವಾ ಪಿಂಚಣಿ ಬೇಕು"],
"pan_voter_id":["PAN card apply","pan card kaise banega","voter id card banana hai","मतदाता पहचान पत्र चाहिए","पैन कार्ड बनवाना है","ಮತದಾರರ ಗುರುತಿನ ಚೀಟಿ ಬೇಕು"]}

@pytest.mark.parametrize("service,utterances",CASES.items())
def test_intent_utterances(service,utterances):
    assert sum(map(len,CASES.values()))>=40
    for utterance in utterances: assert match_intent(utterance)["service_id"]==service,utterance

def test_unknown_utterance_has_no_match():
    assert match_intent("mujhe passport renewal chahiye")["service_id"] is None
