cmake_minimum_required(VERSION 3.21)

project(JsonEditor
    VERSION 0.1.0
    DESCRIPTION "Json Editor"
    LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

if(MSVC)
    add_compile_options(/W4 /utf-8)
else()
    add_compile_options(-Wall -Wextra -Wpedantic)
endif()

if(PROJECT_IS_TOP_LEVEL AND EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/build/dev-env.cmake")
    include("${CMAKE_CURRENT_SOURCE_DIR}/build/dev-env.cmake")
endif()

find_package(Qt6 6.5 REQUIRED COMPONENTS Core Gui Widgets)
qt_standard_project_setup()

qt_add_executable(jsoneditor WIN32 src/main.cpp)
target_link_libraries(jsoneditor PRIVATE Qt6::Core Qt6::Gui Qt6::Widgets)
target_compile_definitions(jsoneditor PUBLIC
    "JSON_EDITOR_VERSION=\"${PROJECT_VERSION}\"")

if(APPLE)
    set_target_properties(jsoneditor PROPERTIES
        MACOSX_BUNDLE TRUE
        OUTPUT_NAME "JsonEditor"
        MACOSX_BUNDLE_BUNDLE_NAME "JsonEditor"
        MACOSX_BUNDLE_GUI_IDENTIFIER "com.mjselan.jsoneditor"
        MACOSX_BUNDLE_SHORT_VERSION_STRING "${PROJECT_VERSION}"
        MACOSX_BUNDLE_BUNDLE_VERSION "${PROJECT_VERSION}")
endif()

if(PROJECT_IS_TOP_LEVEL)
    include(CTest)
endif()
if(BUILD_TESTING)
    find_package(Qt6 6.5 REQUIRED COMPONENTS Test)
    qt_add_executable(test_app tests/test_app.cpp)
    target_link_libraries(test_app PRIVATE Qt6::Core Qt6::Test)
    add_test(NAME test_app COMMAND test_app)
    set_tests_properties(test_app PROPERTIES
        ENVIRONMENT "QT_QPA_PLATFORM=offscreen")
endif()
