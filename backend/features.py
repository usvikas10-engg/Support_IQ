"""Domain-aware, sparse signals learned together with TF-IDF, never forced labels."""
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from scipy.sparse import hstack

# Words can be ambiguous. The classifier learns the weight of each indicator.
GROUPS = {
 "category": [
 r"\b(pay(ment|ing|pal)?|charges?|charged|charg(es|ing)|bill(ing|ed)?|invoice|tax|vat|receipt|pricing|price|refund|transaction|subscription|debited?|discount|renewal|bank|promo|coupon|upi|card|credit|trial|fee|membership|checkout|cost)\w*",
 r"\b(api|webhook|browser|bug|crash|connect|server|websit|error|loading|upload|export|extension|slow|lag|freeze|application|app\b|software|installation|integrat|database|dashboard|android|patch|configuration|version|operating system|debug|sync|glitch|update|outage|import|file|mobile app)\w*",
 r"\b(sign[ -]?in|log[ -]?in|password|reset|account|profile|usernam|permission|verification|authenticat|factor|invitation|invite|access|registration|workspace|suspicious|locked out|otp|avatar|admin|recover|hacked|session)\w*",
 r"\b(order|ship|package|parcel|pick[ -]?up|courier|deliver|return|track|exchange|gift|dispatch|warehouse|damaged|replacement|transit|unopened|item|wrapping|size)\w*",
 r"\b(suggest|feedback|feature|idea|improv|accessib|tutorial|survey|design|roadmap|layout|navigation|interface|usability|keyboard|beta|vote|shortcut|onboarding|customiz|screen reader|menu|request for|please add|consider adding)\w*",
 r"\b(sales|representative|contact|privacy policy|partnership|inquir|hotline|service team|customer service|customer care|live chat|help center|help desk|office|brochure|newsletter|region|enterprise|supervisor|demo|support hours|opening|working hours|call back|callback|phone number|reseller|company services)\w*"
 ],
 "priority":[
 r"\b(critical|urgent|immediate|asap|right away|emergency|severe|at once|deadline|today|tomorrow|priority|escalat)\w*",
 r"\b(outage|unavailable|blocked|blocking|cannot access|locked out|down\b|unusable|impossible|lost access|stopped|completely|entire|whole|every|all users|all our|none of|nobody can|data loss|cannot continue)\w*",
 r"\b(unauthori|suspicious|hacked|compromis|stolen|fraud|twice|deduct|charged after|wrong address|never arrived|damaged|shattered|duplicate charge|missing package)\w*",
 r"\b(help|assist|support me|investigate|review|arrange|update my|change my|request a|would like|i need|check the|waiting|delay|follow up|schedule|set up|correct the|adjust|configur|suggest|cancel|merge|transfer)\w*",
 r"\b(where|what|which|how (long|can|many|do|much)|is there|do you|can i|does|is it possible|information|curious|quick question|no rush|reference|learn more|wondering|just checking|available|supported|policy|documentation|hours)\b",
 r"\b(thank|excellent|love|great|appreciate|easier|smooth|perfect|wonderful|helpful|worked|fantastic|pleased)\w*",
 r"\b(error|incorrect|cannot|won't|does not|stuck|fail|wrong|invalid|expir|problem|issue|not working|confusing|broken|not received|not arrive|keep|slow|unable)\w*"
 ],
 "sentiment":[
 r"\b(thank|appreciat|love|glad|happy|great|impressed|excellent|helpful|kind|wonderful|pleased|enjoy|fantastic|amazing|perfect|brilliant|smooth|easier|easy|friendly|pleasure|beautiful|delight|accurate|good job|worked|ahead of schedule|very useful)\w*",
 r"\b(terrible|furious|disappoint|frustrat|worr|upset|unacceptable|horrible|unhappy|annoy|angry|awful|painful|hate|confus|inconvenien|fed up|tired|ridiculous|terrified|nightmare|mess\b|not happy|bad |poor )\w*",
 r"\b(cannot|can.t|not working|never|no longer|unable|still|missing|disappear|unavailable|stuck|error|crash|slow|wrong|block|broken|broke|problem|did not|fail|incorrect|invalid|late|locked|down\b|expir|damag|lost|hacked|does not|twice|unauthorized|deduct|overdue|keeps|nobody|nothing|waiting|outdated|lag|delay|unreachable)\w*",
 r"\b(would like|please|could|can|how|what|where|when|is there|i need|do you|which|looking for|help me|consider|suggest)\b"
 ]
}
PATTERNS = {target:[re.compile(p,re.I) for p in group] for target,group in GROUPS.items()}

def domain_features(messages,target):
    import numpy as np
    from scipy.sparse import csr_matrix
    values = [[min(3,len(pattern.findall(text))) for pattern in PATTERNS[target]] for text in messages]
    return csr_matrix(np.array(values,dtype=np.float64))

def vectorizers():
    return [
        TfidfVectorizer(ngram_range=(1,2), sublinear_tf=True, max_features=5200),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3,5), min_df=2, max_features=7000, sublinear_tf=True)
    ]

def features(vecs, texts, fit=False):
    word, char = [v.fit_transform(texts) if fit else v.transform(texts) for v in vecs]
    base = hstack([word,char * .72],format="csr")
    return {target:hstack([base,domain_features(texts,target) * (1.30 if target=="sentiment" else .65)],format="csr") for target in GROUPS}
