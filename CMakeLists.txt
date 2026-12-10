cmake_minimum_required(VERSION 3.20)
project(PSXTitle C CXX)
set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH "Shared engine")

# This title ships OpenBIOS only: no retail SCPH1001 dump is available, and the
# framework's default backend list (OpenBIOS;SCPH1001) makes release-mode
# configure fail for want of that image. Declare what is actually built.
set(PSXRECOMP_BIOS_STEMS "OpenBIOS" CACHE STRING "Recompiled BIOS backends this title builds" FORCE)

include("${PSXRECOMP_ROOT}/cmake/PsxTitle.cmake")
psxrecomp_add_title()
