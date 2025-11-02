import os
import re
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import unquote

CONTACTS_DIR = "contacts"
OUTPUT_FILE = "compiled_contacts.xlsx"
SKIP_EMAIL = "sales@getdashplc.com"

# Pre-compiled regex patterns for better performance
REGEX_PATTERNS = {
    'email': re.compile(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b'),
    'phone': re.compile(r'(?:\+?1[\s\-.]?)?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4}\b'),
    'linkedin': re.compile(r'https?://(?:www\.)?linkedin\.com/in/[A-Za-z0-9\-_/%]+'),
    'website': re.compile(r'https?://(?:www\.)?[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/[^\s]*)?'),
    'name_proper': re.compile(r'\b([A-Z][a-z]+ [A-Z][a-z]+)\b'),
    'name_title_context': re.compile(r'([A-Z][a-z]+ [A-Z][a-z]+).*?(?:CEO|President|Founder|Director|Manager)', re.IGNORECASE | re.DOTALL),
    'linkedin_name': re.compile(r'linkedin\.com/in/([a-z0-9\-]+)', re.IGNORECASE),
    'email_name': re.compile(r'([a-z0-9._%+-]+)@', re.IGNORECASE)
}

# Common words to exclude from name matching
COMMON_NON_NAMES = {'Linkedin', 'Skip', 'Home', 'Jobs', 'Messaging', 'Notifications', 
                    'Me', 'For', 'Business', 'Try', 'Premium', 'Keyboard', 'Shortcuts',
                    'Russell Viegas', 'SalesQL', 'Status', 'Online', 'Compose', 'Message'}

columns = [
    "Company Name", "Website", "Full Name", "Email", "Phone",
    "LinkedIn Profile", "Job Title", "Icebreaker"
]

def extract_company_name(filename):
    """Extract clean company name from filename"""
    company = os.path.splitext(filename)[0]
    company = re.sub(r'_CEO_.*$', '', company)
    return company.replace("_", " ").title()

def extract_linkedin_url(content):
    """Extract and clean LinkedIn URL"""
    matches = REGEX_PATTERNS['linkedin'].findall(content)
    if matches:
        url = matches[0].split('?')[0]  # Remove query parameters
        return url.rstrip('/')  # Remove trailing slash
    return ""

def extract_name_from_email(email):
    """Extract name from email address pattern"""
    if not email:
        return ""
    
    match = REGEX_PATTERNS['email_name'].search(email)
    if match:
        email_local = match.group(1)
        
        # Common email patterns
        # chris.elrod@domain -> Chris Elrod
        # chris.elrod1@domain -> Chris Elrod  
        # chris_elrod@domain -> Chris Elrod
        # chriselrod@domain -> Chris Elrod
        # celrod@domain -> (can't extract full name from this)
        
        # Remove numbers from the end
        email_local = re.sub(r'\d+$', '', email_local)
        
        # Replace separators with spaces
        name_parts = re.split(r'[._-]', email_local)
        
        # Filter out empty parts and take first two meaningful parts
        name_parts = [part for part in name_parts if part and len(part) > 1]
        
        if len(name_parts) >= 2:
            first_name = name_parts[0].title()
            last_name = name_parts[1].title()
            return f"{first_name} {last_name}"
        elif len(name_parts) == 1 and len(name_parts[0]) > 5:
            # Single word email - might be firstlast combined
            name_word = name_parts[0]
            # Try to split camelCase or find natural break
            for i in range(3, len(name_word) - 2):
                if name_word[i].isupper():
                    first_name = name_word[:i].title()
                    last_name = name_word[i:].title()
                    return f"{first_name} {last_name}"
    
    return ""

def extract_name_from_linkedin_url(linkedin_url):
    """Extract name from LinkedIn URL pattern"""
    if not linkedin_url:
        return ""
    
    match = REGEX_PATTERNS['linkedin_name'].search(linkedin_url)
    if match:
        # Convert URL slug to proper name: chris-elrod -> Chris Elrod
        name_slug = unquote(match.group(1))  # Handle URL encoding
        name_parts = name_slug.split('-')
        
        # Filter out common non-name parts and take first two meaningful parts
        name_parts = [part for part in name_parts if part and len(part) > 1 and not part.isdigit()]
        
        if len(name_parts) >= 2:
            first_name = name_parts[0].title()
            last_name = name_parts[1].title()
            return f"{first_name} {last_name}"
        elif len(name_parts) == 1:
            # Single part - might be firstlast combined
            name_word = name_parts[0]
            # Try to find natural break (first character of last name is often capitalized)
            for i in range(3, len(name_word) - 2):
                if name_word[i].isupper():
                    first_name = name_word[:i].title()
                    last_name = name_word[i:].title()
                    return f"{first_name} {last_name}"
    
    return ""

def find_name_in_content(content, target_name_parts):
    """Search for a specific name pattern in the content"""
    if not target_name_parts or len(target_name_parts) < 2:
        return ""
    
    first_name, last_name = target_name_parts[0], target_name_parts[1]
    
    # Look for exact name pattern in content
    exact_pattern = re.compile(rf'\b{re.escape(first_name)}\s+{re.escape(last_name)}\b', re.IGNORECASE)
    match = exact_pattern.search(content)
    if match:
        return f"{first_name.title()} {last_name.title()}"
    
    # Look for name with middle initial
    middle_pattern = re.compile(rf'\b{re.escape(first_name)}\s+[A-Z]\.?\s+{re.escape(last_name)}\b', re.IGNORECASE)
    match = middle_pattern.search(content)
    if match:
        return f"{first_name.title()} {last_name.title()}"
    
    return ""

def extract_name(content, linkedin_url="", emails_str=""):
    """Extract full name (first + last) using multiple strategies"""
    candidate_names = []
    
    # Strategy 1: Extract name from LinkedIn URL (most reliable)
    if linkedin_url:
        linkedin_name = extract_name_from_linkedin_url(linkedin_url)
        if linkedin_name and is_valid_name(linkedin_name):
            # Verify this name exists in content
            verified_name = find_name_in_content(content, linkedin_name.lower().split())
            if verified_name:
                return verified_name
            candidate_names.append(linkedin_name)
    
    # Strategy 2: Extract name from email addresses
    if emails_str:
        emails = [email.strip() for email in emails_str.split(';') if email.strip()]
        for email in emails:
            email_name = extract_name_from_email(email)
            if email_name and is_valid_name(email_name) and email_name not in candidate_names:
                # Verify this name exists in content
                verified_name = find_name_in_content(content, email_name.lower().split())
                if verified_name:
                    return verified_name
                candidate_names.append(email_name)
    
    # Strategy 3: Use candidate names from URLs/emails to find matches in content
    for candidate in candidate_names:
        name_parts = candidate.lower().split()
        if len(name_parts) >= 2:
            found_name = find_name_in_content(content, name_parts)
            if found_name:
                return found_name
    
    # Strategy 4: Look for name near job title context
    match = REGEX_PATTERNS['name_title_context'].search(content)
    if match:
        name = match.group(1).strip()
        if (is_valid_name(name) and name not in COMMON_NON_NAMES):
            return name
    
    # Strategy 5: Find all proper names (First Last pattern) in content
    all_names = REGEX_PATTERNS['name_proper'].findall(content)
    for name in all_names:
        if (is_valid_name(name) and 
            name not in COMMON_NON_NAMES and
            not is_common_phrase(name)):
            return name
    
    # Strategy 6: Return the best candidate from URL/email if nothing else found
    if candidate_names:
        return candidate_names[0]
    
    return ""

def is_valid_name(name):
    """Check if a string is a valid first + last name"""
    parts = name.split()
    if len(parts) != 2:
        return False
    
    first, last = parts
    # Both parts should start with capital letter and be reasonable length
    if (len(first) >= 2 and len(last) >= 2 and
        first[0].isupper() and last[0].isupper() and
        first.isalpha() and last.isalpha()):
        return True
    
    return False

def is_common_phrase(text):
    """Check if text is a common phrase rather than a name"""
    common_phrases = {
        'Senior Electrical', 'Technical Development', 'Project Engineer',
        'Product Manager', 'Vice President', 'Account Manager', 'Electrical Engineer'
    }
    return text in common_phrases

def extract_emails(content):
    """Extract and filter emails"""
    emails = set()
    for email in REGEX_PATTERNS['email'].findall(content):
        email_lower = email.lower()
        if email_lower != SKIP_EMAIL and not email_lower.endswith('getdashplc.com'):
            emails.add(email)
    return "; ".join(sorted(emails))

def extract_phones(content):
    """Extract and clean phone numbers"""
    phones = set()
    for phone in REGEX_PATTERNS['phone'].findall(content):
        clean_phone = re.sub(r'[\s\-().]', '', phone)
        if len(clean_phone) == 10:
            clean_phone = f"+1{clean_phone}"
        elif len(clean_phone) == 11 and clean_phone.startswith('1'):
            clean_phone = f"+{clean_phone}"
        
        if len(clean_phone) >= 10:
            phones.add(clean_phone)
    return "; ".join(sorted(phones))

def extract_website(content):
    """Extract company website"""
    for site in REGEX_PATTERNS['website'].findall(content):
        if not any(domain in site for domain in ['linkedin.com', 'facebook.com', 
                                               'twitter.com', 'getdashplc.com']):
            return site
    return ""

def process_file(filename):
    """Process a single contact file"""
    if not filename.endswith(".txt") or "FAILED" in filename.upper():
        return None
    
    filepath = os.path.join(CONTACTS_DIR, filename)
    
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as file:
            content = file.read()
    except Exception as e:
        print(f"❌ Error reading {filename}: {e}")
        return None

    company = extract_company_name(filename)
    
    # Extract data in optimal order
    linkedin_url = extract_linkedin_url(content)
    emails_str = extract_emails(content)
    
    # Extract name using all available clues
    full_name = extract_name(content, linkedin_url, emails_str)
    
    # Extract remaining data
    phones_str = extract_phones(content)
    website = extract_website(content)

    result = {
        "Company Name": company,
        "Website": website,
        "Full Name": full_name,
        "Email": emails_str,
        "Phone": phones_str,
        "LinkedIn Profile": linkedin_url,
        "Job Title": "CEO",
        "Icebreaker": f"Reach out to leadership at {company}"
    }
    
    name_source = "URL" if linkedin_url and full_name and extract_name_from_linkedin_url(linkedin_url) == full_name else \
                 "Email" if emails_str and full_name and any(extract_name_from_email(email) == full_name for email in emails_str.split(';')) else \
                 "Content" if full_name else "None"
    
    print(f"✅ {company:30} | Name: {full_name or 'N/A':20} | Source: {name_source}")
    return result

def main():
    """Main processing function"""
    # Get all files first
    all_files = [f for f in os.listdir(CONTACTS_DIR) if f.endswith('.txt') and 'FAILED' not in f.upper()]
    
    print(f"📁 Processing {len(all_files)} contact files...")
    print("-" * 80)
    
    # Process files in parallel using thread pool
    data = []
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() * 2)) as executor:
        future_to_file = {executor.submit(process_file, filename): filename for filename in all_files}
        
        for future in as_completed(future_to_file):
            result = future.result()
            if result:
                data.append(result)
    
    # Save results
    if data:
        df = pd.DataFrame(data, columns=columns)
        df.to_excel(OUTPUT_FILE, index=False)
        
        # Generate summary
        summary = {
            'Total Companies': len(data),
            'With Full Names': sum(1 for d in data if d['Full Name']),
            'With Emails': sum(1 for d in data if d['Email']),
            'With LinkedIn': sum(1 for d in data if d['LinkedIn Profile']),
            'With Phones': sum(1 for d in data if d['Phone']),
            'With Websites': sum(1 for d in data if d['Website'])
        }
        
        print("-" * 80)
        print(f"\n📊 Processing Complete!")
        print(f"✅ Saved {len(data)} contacts to: {OUTPUT_FILE}")
        print(f"\n📈 Summary:")
        for key, value in summary.items():
            percentage = (value/len(data)*100) if len(data) > 0 else 0
            print(f"   {key}: {value} ({percentage:.1f}%)")
    else:
        print("❌ No valid contact data found!")

if __name__ == "__main__":
    main()