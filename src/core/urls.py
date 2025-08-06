

first_page = "https://enkacorpus.iliauni.edu.ge/text_blocks/advanced_search?exact_match=0&locale=ka&original_language=both&page=1&search_text_block_pair%5Bsupergroup_ids%5D%5B%5D=1"

def getAllPages() -> list[str]:
    
    sub_string = "page="
    index = first_page.find(sub_string) + len(sub_string)
    
    for i in range(2,28585):
        next_page = first_page
        next_page[index] = i