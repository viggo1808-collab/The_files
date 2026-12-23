import re
def own(d):
    """His own words only: no quoted block, no link cards, no 'View video', no RT link. Mentions and hashtags stay whole."""
    d=re.sub(r'(?s)<p>Quoted <a.*','',d); d=re.sub(r'(?s)<blockquote>.*?</blockquote>','',d)
    d=re.sub(r'(?s)<a [^>]*>(?:(?!</a>).)*?(?:invisible|ellipsis|View video|View image|https?://)(?:(?!</a>).)*</a>',' ',d)
    d=re.sub(r'(?i)<br\s*/?>|</p>|</div>',' ',d); d=re.sub(r'<[^>]+>','',d); d=re.sub(r'Removed from Truth Social\.\s*Removal detected\s*\S+','',d)
    return re.sub(r'RT:?\s*https?://truthsocial\.com/users/[^/\s]+/statuses/\d+','',d)
