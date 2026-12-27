# PaPILO asks CMake for Boost. CMake 4 has no FindBoost any more, and Boost's archive has no CMake
# package. This file is enough for "found": we need only headers, and the recipe gives their path.
if(NOT TARGET Boost::boost)
  add_library(Boost::boost INTERFACE IMPORTED)
endif()
