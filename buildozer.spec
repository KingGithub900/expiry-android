[app]
title = Expiry Products
package.name = expiryproducts
package.domain = org.healthlife
source.dir = .
source.include_exts = py,json,png,jpg,jpeg,webp
version = 1.0.0
requirements = python3,kivy,plyer,pillow,arabic-reshaper,python-bidi
orientation = portrait
fullscreen = 0
android.permissions = READ_MEDIA_IMAGES,READ_EXTERNAL_STORAGE
android.api = 35
android.minapi = 23
android.archs = arm64-v8a,armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1