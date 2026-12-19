import subprocess
import sys

SERVICE = 'io.github.riyaniii.Kaori'

if sys.platform == 'linux':
    import gi
    gi.require_version('Secret', '1')
    from gi.repository import Secret

    SCHEMA = Secret.Schema.new(
        SERVICE,
        Secret.SchemaFlags.NONE,
        {
            'url': Secret.SchemaAttributeType.STRING,
            'username': Secret.SchemaAttributeType.STRING,
        },
    )

elif sys.platform == 'win32':
    # Windows Credential Manager through advapi32 (no extra dependencies).
    import ctypes
    from ctypes import wintypes

    CRED_TYPE_GENERIC = 1
    CRED_PERSIST_LOCAL_MACHINE = 2

    class FILETIME(ctypes.Structure):
        _fields_ = [
            ('dwLowDateTime', wintypes.DWORD),
            ('dwHighDateTime', wintypes.DWORD),
        ]

    class CREDENTIAL(ctypes.Structure):
        _fields_ = [
            ('Flags', wintypes.DWORD),
            ('Type', wintypes.DWORD),
            ('TargetName', wintypes.LPWSTR),
            ('Comment', wintypes.LPWSTR),
            ('LastWritten', FILETIME),
            ('CredentialBlobSize', wintypes.DWORD),
            ('CredentialBlob', ctypes.POINTER(ctypes.c_ubyte)),
            ('Persist', wintypes.DWORD),
            ('AttributeCount', wintypes.DWORD),
            ('Attributes', ctypes.c_void_p),
            ('TargetAlias', wintypes.LPWSTR),
            ('UserName', wintypes.LPWSTR),
        ]

    _advapi32 = ctypes.WinDLL('advapi32', use_last_error=True)

    _advapi32.CredWriteW.argtypes = [ctypes.POINTER(CREDENTIAL), wintypes.DWORD]
    _advapi32.CredWriteW.restype = wintypes.BOOL
    _advapi32.CredReadW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
        ctypes.POINTER(ctypes.POINTER(CREDENTIAL))]
    _advapi32.CredReadW.restype = wintypes.BOOL
    _advapi32.CredDeleteW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
    _advapi32.CredDeleteW.restype = wintypes.BOOL
    _advapi32.CredFree.argtypes = [ctypes.c_void_p]
    _advapi32.CredFree.restype = None

    def _win_target(url: str, username: str) -> str:
        return f'{SERVICE}:{username}@{url}'

    def _win_save(url: str, username: str, password: str) -> None:
        blob = password.encode('utf-16-le')
        buffer = (ctypes.c_ubyte * len(blob)).from_buffer_copy(blob)
        credential = CREDENTIAL()
        credential.Type = CRED_TYPE_GENERIC
        credential.TargetName = _win_target(url, username)
        credential.UserName = username
        credential.CredentialBlobSize = len(blob)
        credential.CredentialBlob = ctypes.cast(
            buffer, ctypes.POINTER(ctypes.c_ubyte))
        credential.Persist = CRED_PERSIST_LOCAL_MACHINE
        if not _advapi32.CredWriteW(ctypes.byref(credential), 0):
            raise ctypes.WinError(ctypes.get_last_error())

    def _win_load(url: str, username: str) -> str:
        pointer = ctypes.POINTER(CREDENTIAL)()
        if not _advapi32.CredReadW(_win_target(url, username),
                                   CRED_TYPE_GENERIC, 0, ctypes.byref(pointer)):
            return ''
        try:
            credential = pointer.contents
            size = credential.CredentialBlobSize
            if not size:
                return ''
            raw = ctypes.string_at(credential.CredentialBlob, size)
            return raw.decode('utf-16-le')
        finally:
            _advapi32.CredFree(ctypes.cast(pointer, ctypes.c_void_p))

    def _win_forget(url: str, username: str) -> None:
        _advapi32.CredDeleteW(_win_target(url, username), CRED_TYPE_GENERIC, 0)


def account_name(url: str, username: str) -> str:
    return f'{username}@{url}'


def save_password(url: str, username: str, password: str) -> None:
    try:
        if sys.platform == 'linux':
            Secret.password_store_sync(
                SCHEMA, {'url': url, 'username': username},
                Secret.COLLECTION_DEFAULT, f'Kaori login for {url}', password, None)
        elif sys.platform == 'darwin':
            subprocess.run(
                ['security', 'add-generic-password', '-U', '-s', SERVICE,
                 '-a', account_name(url, username), '-w', password],
                check=True, capture_output=True)
        elif sys.platform == 'win32':
            _win_save(url, username, password)
    except Exception as error:
        print(f'[kaori] saving the password failed: {error}')


def load_password(url: str, username: str) -> str:
    try:
        if sys.platform == 'linux':
            return Secret.password_lookup_sync(
                SCHEMA, {'url': url, 'username': username}, None) or ''
        if sys.platform == 'darwin':
            result = subprocess.run(
                ['security', 'find-generic-password', '-s', SERVICE,
                 '-a', account_name(url, username), '-w'],
                capture_output=True, text=True)
            return result.stdout.strip() if result.returncode == 0 else ''
        if sys.platform == 'win32':
            return _win_load(url, username)
    except Exception as error:
        print(f'[kaori] loading the password failed: {error}')
    return ''


def forget_password(url: str, username: str) -> None:
    try:
        if sys.platform == 'linux':
            Secret.password_clear_sync(SCHEMA, {'url': url, 'username': username}, None)
        elif sys.platform == 'darwin':
            subprocess.run(
                ['security', 'delete-generic-password', '-s', SERVICE,
                 '-a', account_name(url, username)],
                capture_output=True)
        elif sys.platform == 'win32':
            _win_forget(url, username)
    except Exception as error:
        print(f'[kaori] forgetting the password failed: {error}')
