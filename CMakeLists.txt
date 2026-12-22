cmake_minimum_required(VERSION 3.20)

project(MIRE_Missing_Person_Identification_and_Recovery_Engine VERSION 0.1.0 LANGUAGES CXX)

add_executable(mire_cpp_smoke main.cpp)
target_compile_features(mire_cpp_smoke PRIVATE cxx_std_17)

if(MSVC)
    target_compile_options(mire_cpp_smoke PRIVATE /W4 /WX)
else()
    target_compile_options(mire_cpp_smoke PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()

include(CTest)
if(BUILD_TESTING)
    add_test(NAME mire_cpp_smoke_test COMMAND mire_cpp_smoke)
endif()
