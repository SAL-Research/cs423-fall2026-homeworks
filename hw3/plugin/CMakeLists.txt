# Out-of-tree student plugin: builds every *.cpp in this directory into one shared
# library that registers extra Ramulator components (schedulers, plugins, ...).
# The Ramulator tree at RAMULATOR_ROOT is used read-only (prebuilt libramulator.so).
cmake_minimum_required(VERSION 3.14)
project(cs423_ramulator_student CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
set(RAMULATOR_ROOT "/opt/ramulator2" CACHE PATH "Prebuilt Ramulator 2.1 tree")
file(GLOB STUDENT_SRCS CONFIGURE_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/src/*.cpp)
add_library(student_ext SHARED ${STUDENT_SRCS})
target_include_directories(student_ext PRIVATE
  ${RAMULATOR_ROOT}/src ${RAMULATOR_ROOT}/ext/fmt/include ${RAMULATOR_ROOT}/ext/yaml-cpp/include)
target_link_libraries(student_ext PRIVATE ${RAMULATOR_ROOT}/libramulator.so)
set_target_properties(student_ext PROPERTIES BUILD_RPATH ${RAMULATOR_ROOT})
