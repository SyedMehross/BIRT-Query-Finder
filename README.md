Robust scanner to find a search string inside BIRT .rptdesign query text elements.
- Handles XML namespaces by using the local tag name.
- Uses case-insensitive substring matching on attribute 'name' (e.g. contains 'querytext').
- Validates BASE_DIR exists.
- Loads search query from search_query.txt or HARDCODED_QUERY variable.
  
