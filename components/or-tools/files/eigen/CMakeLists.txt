# In place of Eigen. OR-Tools asks for this target, but only PDLP and MathOpt use it. Both are off.
add_library(Eigen3::Eigen INTERFACE IMPORTED GLOBAL)
