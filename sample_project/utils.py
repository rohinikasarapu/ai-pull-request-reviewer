import sys

def aggregate_data_strings(string_list):
    result = ""
    # String accumulation inside loop (+=(AugAssign))
    for item in string_list:
        result += item
    return result

def get_elements_by_index(arr):
    # Potential off-by-one IndexError
    # arr[i] accessed when i == len(arr)
    elements = []
    for i in range(len(arr) + 1):
        try:
            elements.append(arr[i])
        except:  # bare except handler
            pass
    return elements
