import os
import re
import pandas as pd

PAGES_DIR = "clutch_pages"
OUTPUT_FILE = "clutch_data.xlsx"

def get_incremented_filename(base_filename):
    """Generate an incremented filename if the base filename already exists."""
    name, ext = os.path.splitext(base_filename)
    counter = 1
    new_filename = base_filename
    
    # Check if base filename exists
    while os.path.exists(new_filename):
        # Extract number from filename if it follows the pattern
        match = re.match(r"(.*?)(\d+)$", name)
        if match:
            base_name = match.group(1)
            counter = int(match.group(2)) + 1
            name = f"{base_name}{counter}"
        else:
            name = f"{name}_{counter}"
            counter += 1
        
        new_filename = f"{name}{ext}"
    
    return new_filename

def parse_company_block(block_lines):
    """Extract company name and services with percentages."""
    company = {
        "Company Name": "N/A",
        "Services Offered": "N/A"
    }

    # Company name - look for lines containing "Logotype"
    for line in block_lines:
        if "Logotype" in line:
            # Extract company name by removing "Logotype" and cleaning up
            company_name = line.replace("Logotype", "").strip()
            company["Company Name"] = company_name
            break

    # Services - look for the services section
    services_combined = []
    services_section = False
    
    for i, line in enumerate(block_lines):
        line = line.strip()
        
        # Look for the start of services section
        if "services provided" in line.lower():
            services_section = True
            continue
            
        # If we're in the services section, look for percentage lines
        if services_section:
            # Stop if we hit a line that doesn't contain % or is empty
            if not line or "%" not in line:
                # But check if it's a "+X services" line first
                if line.startswith("+") and "service" in line.lower():
                    continue
                elif "read more" in line.lower() or "view profile" in line.lower():
                    break
                elif any(keyword in line.lower() for keyword in ["founded", "launched", "established", "based in"]):
                    break
                else:
                    continue
            
            # Extract service and percentage using regex
            match = re.match(r"(\d+%)?\s*(.+)", line)
            if match:
                percentage = match.group(1) or ""
                service_name = match.group(2).strip()
                
                # Skip lines that are just numbers or don't look like services
                if service_name and not service_name.isdigit():
                    if percentage:
                        services_combined.append(f"{service_name} ({percentage})")
                    else:
                        services_combined.append(service_name)
    
    company["Services Offered"] = " / ".join(services_combined) if services_combined else "N/A"
    
    return company

def parse_file(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Split by company blocks - use a more reliable delimiter
    blocks = re.split(r"Read more\s*View Profile", content)
    companies = []
    
    for block in blocks:
        if not block.strip():
            continue
            
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        
        # Only process blocks that look like company entries
        if any("Logotype" in line for line in lines):
            company_data = parse_company_block(lines)
            if company_data["Company Name"] != "N/A":
                companies.append(company_data)
    
    return companies

def main():
    all_companies = []
    
    if not os.path.exists(PAGES_DIR):
        print(f"Error: Directory '{PAGES_DIR}' does not exist")
        return
        
    for filename in sorted(os.listdir(PAGES_DIR)):
        if filename.endswith(".txt"):
            file_path = os.path.join(PAGES_DIR, filename)
            print(f"Processing {filename}...")
            try:
                companies = parse_file(file_path)
                all_companies.extend(companies)
                print(f"  Found {len(companies)} companies")
            except Exception as e:
                print(f"  Error processing {filename}: {e}")
    
    # Save to Excel with incremented filename if needed
    if all_companies:
        df = pd.DataFrame(all_companies)
        
        # Get the final filename (incremented if needed)
        final_filename = get_incremented_filename(OUTPUT_FILE)
        df.to_excel(final_filename, index=False)
        print(f"Saved {len(all_companies)} companies to {final_filename}")
        
        # Print a sample for verification
        print("\nSample of extracted data:")
        print(df.head().to_string())
    else:
        print("No companies found to save.")

if __name__ == "__main__":
    main()