"""Six Figs job types.

Puts every role in one of four job types: Creative, Media, CXM or PR.

The rule, in order:
  1. The title. A clear cue in the title decides (for example "Paid Search" is Media,
     "Copywriter" is Creative, "CRM" is CXM, "Corporate Affairs" is PR).
  2. The function. Media, creative and PR functions keep their own type.
  3. The agency. Client leadership, strategy, project management, analytics and other
     shared functions take the type of work the agency is known for.

Health agencies count as Creative, unless the title says media, CXM or PR.
CXM means customer experience management: CRM, loyalty, lifecycle, marketing technology,
customer data and digital experience.
"""
import re

TYPES = ["Creative", "Media", "CXM", "PR"]
CREATIVE, MEDIA, CXM, PR = range(4)

# What each agency is known for. Agencies not named here count as Creative.
AGENCY = {
    MEDIA: """omnicom media|wpp media|omd|spark foundry|zenith|phm|flywheel|starcom|phd|hearts & science|initiative|
        um|pmg|wpromote|kepler group|publicis collective|publicis commerce|pmx|platform at publicis|mediahub ww|dentsu|
        interpublic|publicis media|power digital|infinite roar|podean|plus|agency d7|profitero+|
        apex exchange|iprospect|myco|dysrupt|ims|pattern|directive|jellyfish|acadia|mars united commerce|cj|
        go fish digital""",
    CXM: """digitas|razorfish|razorfish health|publicis sapient|publicis digital experience|critical mass|rapp|targetbase|
        epsilon|credera|omnicom precision marketing|ocx|groupeconnect|code and theory|wongdoody|adelphi|omni|
        huge|instrument|publicis re:sources global|orchard""",
    PR: """weber shandwick|fleishmanhillard|golin ketchum|omnicom public relations|msl|porter novelli|gmmb|mmc|
        influential|viral nation|whalar|highwire|mission north|berlinrosen""",
}
HOME = {}
for _t, _names in AGENCY.items():
    for _n in _names.split("|"):
        HOME[" ".join(_n.split())] = _t

R_PR = re.compile(
    r"\bpr\b|public relations|publicist|media relations|press (office|secretary|relations|manager|lead)|influencer|\bcreators?\b|corporate affairs|public affairs|"
    r"external affairs|reputation|issues (&|and) crisis|"
    r"(corporate|internal|external|executive|policy|product|brand|employee|crisis|financial|consumer|technology|health|healthcare|"
    r"strategic|global|earned|engineering|research|entertainment|social impact|people|business|regional|studio) communications?\b|"
    r"brand,? communications|communications (&|and) social|communications (manager|director|lead|specialist|principal|associate|coordinator|partner|strategist)|head of communications|"
    r"(director|manager|lead|vp|vice president),? (of )?communications?\b|earned media", re.I)
R_NOT_PR = re.compile(r"communications? (planning|strategy|design)|comms planning|content creator|medical communications|"
                      r"unified communications", re.I)
R_CXM = re.compile(
    r"\bcrm\b|\bcxm?\b|customer experience|(?<!employee )lifecycle|loyalty|retention|personali[sz]ation|martech|"
    r"marketing technolog|marketing (automation|cloud)|\bemail\b|salesforce|\bcdp\b|customer data|customer (engagement|insight|journey|"
    r"marketing|relationship)|experience (strateg|design|architect|lead|director)|decision(ing| sciences?)|adobe|braze|web analytics|"
    r"\bsfmc\b|technology strateg|data (and|&) identity|digital transformation|enterprise architect|digital experience|\bux\b|user experience|service design|shopify|e-?commerce (experience|platform|technolog)", re.I)
R_CREATIVE = re.compile(
    r"creative (director|strateg|technolog|lead|manager|producer|operations|resource|services|partner|product|copy|develop|design)|"
    r"\bcreative\b|copy ?writ|\bcopy\b|art (director|supervisor|producer|buyer)|associate art|\bdesigner|design (director|lead|manager)|"
    r"\bdesign\b|\bartist\b|illustrat|animat|motion|photo|video (editor|producer|director)|videograph|\bvideo content|\beditor\b|editorial|"
    r"content (creator|producer|strateg|manager|director|lead|design)|\bproducer\b|post.?production|studio (manager|artist|director)|"
    r"brand (strateg|design|market|planner|manager|director)|experiential|\bevents?\b|proofread|presentation|retouch|storyteller", re.I)
R_MEDIA = re.compile(
    r"\bmedia\b|paid (search|social)|\bsearch\b|\bs[ae][mo]\b|\bseo\b|\bppc\b|programmatic|ad ?ops|ad operations|traffick|biddable|"
    r"investment|media buy|\bbuyer\b|performance market|performance (lead|director|manager)|retail media|marketplace|affiliate|"
    r"addressable|\bctv\b|\bott\b|display|shopping|acquisition|audience|national video|local (video|activation|broadcast)|"
    r"ad (sales|tech|format|product|platform|quality|serv)|\bads\b|advertising sales|connections (planning|strateg)|communications? planning|"
    r"comms planning|channel (planning|strateg)|out.of.home|\booh\b", re.I)

MEDIA_FN = {0, 1, 2, 3, 4, 13}   # planning, investment, programmatic, search and social, commerce, ad sales
CREATIVE_FN = {8, 15}            # creative and design, experiential
SHARED_FN = {5, 6, 7, 9, 14, 16, 17}


def home(emp):
    """The type of work an employer is known for."""
    name, parent, kind = emp[0].strip().lower(), (emp[1] or "").strip().lower(), emp[2]
    if name in HOME:
        return HOME[name]
    if kind in (2, 3, 4):        # retail media, platforms and publishers, ad tech
        return MEDIA
    return CREATIVE


def job_type(title, fn, emp):
    t = title or ""
    agency = emp[2] in (0, 1)
    h = home(emp)
    pr = bool(R_PR.search(t)) and not R_NOT_PR.search(t)
    cx = bool(R_CXM.search(t))
    cr = bool(R_CREATIVE.search(t))
    md = bool(R_MEDIA.search(t))

    if fn == 13 and not agency:                      # selling ads and partnerships
        return CREATIVE if re.search(r"creative (director|strateg|lead|producer)|\bdesigner", t, re.I) else MEDIA
    if fn in CREATIVE_FN:
        if fn == 8 and h == MEDIA and agency and not cr:
            return MEDIA                             # "Manager, Video" at a media agency buys video
        if fn == 8 and not cr and re.search(r"display|paid|programmatic|performance market", t, re.I):
            return MEDIA
        if pr and not cr:
            return PR
        if cx and re.search(r"\bcrm\b|\bemail\b|lifecycle|loyalty|customer experience|\bcxm?\b|\bux\b|user experience|"
                            r"experience (strateg|design|architect)|service design|digital experience", t, re.I):
            return CXM
        return CREATIVE
    if fn == 12:
        return CREATIVE if re.search(r"content creator|copywriter|designer", t, re.I) else PR
    if pr and not (fn in MEDIA_FN and md):
        return PR
    if cx and not (fn in (0, 1, 2) or (fn == 3 and md)):
        return CXM
    if h == PR and agency and fn in MEDIA_FN and not md:
        return PR                                    # planning and social roles at a PR agency
    if fn in (0, 1, 2, 4):
        return MEDIA
    if fn == 3:
        if re.search(r"creative (operations|director|strateg|producer|lead)", t, re.I):
            return CREATIVE
        if cr and not md:
            return CREATIVE
        if re.search(r"community|organic social|social (content|editor|video)", t, re.I) and not re.search(r"paid", t, re.I):
            return CREATIVE
        return MEDIA
    if fn == 13:                                     # account roles at agencies
        return MEDIA if md else h
    if fn == 11:                                     # CRM, lifecycle and growth
        if agency and re.search(r"growth|new business|business development|alliances", t, re.I):
            return h                                 # new business at an agency
        return MEDIA if md else CXM
    if fn == 10:                                     # brand and product marketing
        if md or re.search(r"growth|paid|demand gen", t, re.I):
            return MEDIA
        if emp[2] in (2, 3, 4) and re.search(r"product manager", t, re.I) and re.search(r"advertis|exchange|auction", t, re.I):
            return MEDIA                             # building ad products
        return CREATIVE
    # shared functions: a clear title cue first, then the agency
    if md:
        return MEDIA
    if cr and h != PR:
        return CREATIVE if not (fn == 7 and h == CXM) else CXM
    if fn == 5 and h == CREATIVE:
        return CXM                                   # customer data and insight at a creative agency or a brand
    if fn == 16 and agency and h != PR:
        return CXM                                   # consulting and transformation
    return h
