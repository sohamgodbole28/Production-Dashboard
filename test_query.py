import urllib.request
import urllib.parse

url = 'http://127.0.0.1:8000/?fitting_types=BEND&fitting_types=TEE'
try:
    with urllib.request.urlopen(url) as resp:
        html = resp.read().decode('utf-8')
        print("Status Code:", resp.status)
        
        # Check if the export button link contains the parameters
        if '/export?fitting_types=BEND&fitting_types=TEE' in html:
            print("SUCCESS: Export link preserves multi-select parameters.")
        else:
            print("FAILURE: Export link does NOT preserve multi-select parameters.")
            # Print a snippet of the export link to debug
            idx = html.find('/export?')
            if idx != -1:
                print("Export link found as:", html[idx:idx+150])
                
        # Check if pagination/sorting links contain them
        if '/?fitting_types=BEND&fitting_types=TEE&pps_no=&part_code=&sort_by=date' in html or '/?fitting_types=BEND&amp;fitting_types=TEE&amp;pps_no=&amp;part_code=&amp;sort_by=date' in html:
            print("SUCCESS: Pagination/sorting links preserve parameters.")
        else:
            print("FAILURE: Pagination/sorting links do NOT preserve parameters.")
            idx = html.find('sort_by=date')
            if idx != -1:
                print("Sorting link found as:", html[idx-100:idx+100])
except Exception as e:
    print("Error:", e)
