

# run with: cmake --build build -j
# reset: cmake --fresh -S . -B build
cmake_minimum_required(VERSION 3.20)
project(Jupiter LANGUAGES CXX C)



 enable_testing()

 set(CMAKE_EXPORT_COMPILE_COMMANDS ON)


set(BUILD_UT OFF CACHE BOOL "Disable wavelib unit tests" FORCE)

add_subdirectory(external/wavelib)



set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Dependencies
find_package(OpenCV REQUIRED)

# CMakeLists.txt
find_package(nlohmann_json 3.11.3 REQUIRED)

include(FetchContent)

FetchContent_Declare(
    plog
    GIT_REPOSITORY https://github.com/SergiusTheBest/plog.git
    GIT_TAG 1.1.11
    GIT_SHALLOW TRUE
)



FetchContent_MakeAvailable(plog)

FetchContent_Declare(
  googletest
  URL https://github.com/google/googletest/archive/03597a01ee50ed33e9dfd640b249b4be3799d395.zip
)
FetchContent_MakeAvailable(googletest)
 include(GoogleTest)


# Sources
file(GLOB SOURCES CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/src/*.cpp"
)

    list(REMOVE_ITEM SOURCES
    "${CMAKE_CURRENT_SOURCE_DIR}/src/main.cpp"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/experiments/experiments.cpp"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/test.cpp"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/test_helpers.cpp"
)

message(STATUS "Sources: ${SOURCES}")

add_executable(jupiter src/main.cpp ${SOURCES})

add_library(project_dependencies INTERFACE)

target_link_libraries(project_dependencies INTERFACE
 ${OpenCV_LIBS}
    wavelib
        plog::plog
        nlohmann_json::nlohmann_json
)


# add_executable(experiment src/experiments/experiment.cpp ${SOURCES})

foreach(target jupiter)

    target_include_directories(${target} PRIVATE
        "${CMAKE_CURRENT_SOURCE_DIR}/include"
        "${CMAKE_CURRENT_SOURCE_DIR}/external/wavelib/header"
        ${OpenCV_INCLUDE_DIRS}
    )

    # target_link_directories(${target} PRIVATE
    #     "${CMAKE_CURRENT_SOURCE_DIR}/external/wavelib/build/Bin"
    # )

    target_link_libraries(${target} PRIVATE
       project_dependencies
    )

    if(MSVC)
        target_compile_options(${target} PRIVATE /W4)
    else()
        target_compile_options(${target} PRIVATE -Wall -Wextra)
    endif()

    # target_compile_options(${target} PRIVATE
    #     -Wall
    #     -Wextra
    #     -g
    # )
endforeach()





function(add_module_tests MODULE_NAME)
        file(GLOB TEST_SOURCES CONFIGURE_DEPENDS
         "${CMAKE_CURRENT_SOURCE_DIR}/tests/${MODULE_NAME}_test.cc")
        if(TEST_SOURCES)
        add_executable(${MODULE_NAME}_test ${TEST_SOURCES} ${SOURCES})
        target_link_libraries(${MODULE_NAME}_test PRIVATE GTest::gtest_main project_dependencies)
         target_include_directories(${MODULE_NAME}_test PRIVATE
        "${CMAKE_CURRENT_SOURCE_DIR}/include"
         "${CMAKE_CURRENT_SOURCE_DIR}/external/wavelib/header"
        ${OpenCV_INCLUDE_DIRS}
    )
        gtest_discover_tests(${MODULE_NAME}_test)
        endif()
endfunction()


    
add_module_tests(configuration)
    
file(GLOB TEST_SOURCES CONFIGURE_DEPENDS
         "${CMAKE_CURRENT_SOURCE_DIR}/tests/*_test.cc")
add_executable(jupiter_test ${TEST_SOURCES} ${SOURCES})

set_target_properties(jupiter PROPERTIES
    INSTALL_RPATH "$ORIGIN/lib"
)

install(TARGETS jupiter
    RUNTIME DESTINATION .
)

set_target_properties(jupiter PROPERTIES
    BUILD_RPATH "$ORIGIN/lib"
    INSTALL_RPATH "$ORIGIN/lib"
)

target_link_libraries(
    jupiter_test
    GTest::gtest_main
    project_dependencies
)

target_include_directories(jupiter_test PRIVATE
        "${CMAKE_CURRENT_SOURCE_DIR}/include"
         "${CMAKE_CURRENT_SOURCE_DIR}/external/wavelib/header"
        ${OpenCV_INCLUDE_DIRS}
    )

gtest_discover_tests(jupiter_test)

option(ENABLE_PROFILING "Enable gprof profiling" OFF)

if(ENABLE_PROFILING)
    target_compile_options(jupiter PRIVATE -pg)
    target_link_options(jupiter PRIVATE -pg)
endif()