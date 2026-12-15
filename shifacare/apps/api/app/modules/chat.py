EMERGENCY_TERMS=['chest pain','chest pressure',"can't breathe",'cannot breathe','difficulty breathing','trouble breathing','shortness of breath','severe bleeding','heart attack','saans nahi','seene mein dard','saans nahin','saans nahi aa','saans phool']
MEDICAL_ADVICE_TERMS=['medicine','medication','diagnos','what should i take','dawa','which tablet']
def is_emergency(message):
    value=message.lower()
    return any(term in value for term in EMERGENCY_TERMS)
def is_medical_advice(message):
    value=message.lower()
    return any(term in value for term in MEDICAL_ADVICE_TERMS)
