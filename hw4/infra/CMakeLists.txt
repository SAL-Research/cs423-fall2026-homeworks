# HW4 infrastructure library (given, do not edit): warm-up frontend, refresh manager, activation counter, PARA,
# and the row-open-time cap. Built once by scripts/setup.sh into infra/build/libhw4_infra.so.
# The Ramulator tree at RAMULATOR_ROOT is used read-only (prebuilt libramulator.so).
cmake_minimum_required(VERSION 3.14)
project(cs423_hw4_infra CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
set(RAMULATOR_ROOT "/opt/ramulator2" CACHE PATH "Prebuilt Ramulator 2.1 tree")
file(GLOB INFRA_SRCS CONFIGURE_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/src/*.cpp)
add_library(hw4_infra SHARED ${INFRA_SRCS})
target_include_directories(hw4_infra PRIVATE
  ${RAMULATOR_ROOT}/src ${RAMULATOR_ROOT}/ext/fmt/include ${RAMULATOR_ROOT}/ext/yaml-cpp/include)
target_link_libraries(hw4_infra PRIVATE ${RAMULATOR_ROOT}/libramulator.so)
set_target_properties(hw4_infra PROPERTIES BUILD_RPATH ${RAMULATOR_ROOT})
