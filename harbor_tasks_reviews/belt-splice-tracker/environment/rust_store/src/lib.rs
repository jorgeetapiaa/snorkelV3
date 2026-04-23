use std::ffi::CStr;
use std::os::raw::{c_char, c_int, c_void};
use std::slice;

pub struct SledDB {
    inner: sled::Db,
}

#[no_mangle]
pub extern "C" fn sled_open(path: *const c_char) -> *mut SledDB {
    if path.is_null() {
        return std::ptr::null_mut();
    }
    let path_str = match unsafe { CStr::from_ptr(path) }.to_str() {
        Ok(s) => s,
        Err(_) => return std::ptr::null_mut(),
    };
    match sled::open(path_str) {
        Ok(db) => Box::into_raw(Box::new(SledDB { inner: db })),
        Err(_) => std::ptr::null_mut(),
    }
}

#[no_mangle]
pub extern "C" fn sled_close(db: *mut SledDB) {
    if !db.is_null() {
        unsafe {
            let _ = Box::from_raw(db);
        }
    }
}

#[no_mangle]
pub extern "C" fn sled_insert(
    db: *mut SledDB,
    key: *const u8,
    key_len: usize,
    value: *const u8,
    value_len: usize,
) -> c_int {
    if db.is_null() || key.is_null() || value.is_null() {
        return -1;
    }
    let db = unsafe { &*db };
    let key = unsafe { slice::from_raw_parts(key, key_len) };
    let value = unsafe { slice::from_raw_parts(value, value_len) };
    match db.inner.insert(key, value) {
        Ok(_) => 0,
        Err(_) => -1,
    }
}

#[no_mangle]
pub extern "C" fn sled_get(
    db: *mut SledDB,
    key: *const u8,
    key_len: usize,
    value_out: *mut *mut u8,
    value_len_out: *mut usize,
) -> c_int {
    if db.is_null() || key.is_null() || value_out.is_null() || value_len_out.is_null() {
        return -1;
    }
    let db = unsafe { &*db };
    let key = unsafe { slice::from_raw_parts(key, key_len) };
    match db.inner.get(key) {
        Ok(Some(val)) => {
            let len = val.len();
            let buf = unsafe { libc_malloc(len) };
            if buf.is_null() {
                return -1;
            }
            unsafe {
                std::ptr::copy_nonoverlapping(val.as_ref().as_ptr(), buf, len);
                *value_out = buf;
                *value_len_out = len;
            }
            0
        }
        Ok(None) => 1,
        Err(_) => -1,
    }
}

fn libc_malloc(size: usize) -> *mut u8 {
    let layout = match std::alloc::Layout::from_size_align(size, 1) {
        Ok(l) => l,
        Err(_) => return std::ptr::null_mut(),
    };
    if size == 0 {
        return std::ptr::null_mut();
    }
    unsafe { std::alloc::alloc(layout) }
}

#[no_mangle]
pub extern "C" fn sled_free_value(value: *mut u8, value_len: usize) {
    if !value.is_null() && value_len > 0 {
        let layout = match std::alloc::Layout::from_size_align(value_len, 1) {
            Ok(l) => l,
            Err(_) => return,
        };
        unsafe {
            std::alloc::dealloc(value, layout);
        }
    }
}

#[no_mangle]
pub extern "C" fn sled_delete(db: *mut SledDB, key: *const u8, key_len: usize) -> c_int {
    if db.is_null() || key.is_null() {
        return -1;
    }
    let db = unsafe { &*db };
    let key = unsafe { slice::from_raw_parts(key, key_len) };
    match db.inner.remove(key) {
        Ok(_) => 0,
        Err(_) => -1,
    }
}

pub type SledScanCallback = extern "C" fn(
    key: *const u8,
    key_len: usize,
    value: *const u8,
    value_len: usize,
    ctx: *mut c_void,
);

#[no_mangle]
pub extern "C" fn sled_scan_prefix(
    db: *mut SledDB,
    prefix: *const u8,
    prefix_len: usize,
    callback: SledScanCallback,
    ctx: *mut c_void,
) -> c_int {
    if db.is_null() || prefix.is_null() {
        return -1;
    }
    let db = unsafe { &*db };
    let prefix = unsafe { slice::from_raw_parts(prefix, prefix_len) };
    for item in db.inner.scan_prefix(prefix) {
        match item {
            Ok((k, v)) => {
                callback(k.as_ref().as_ptr(), k.len(), v.as_ref().as_ptr(), v.len(), ctx);
            }
            Err(_) => return -1,
        }
    }
    0
}

#[no_mangle]
pub extern "C" fn sled_flush(db: *mut SledDB) -> c_int {
    if db.is_null() {
        return -1;
    }
    let db = unsafe { &*db };
    match db.inner.flush() {
        Ok(_) => 0,
        Err(_) => -1,
    }
}
