# In place of RE2. OR-Tools asks for this target, but only file parsers that we remove use it.
add_library(re2::re2 INTERFACE IMPORTED GLOBAL)
