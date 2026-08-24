"""Check and fix TAP adapter registry settings."""
import winreg
import sys

def main():
    print("\n=== TAP ADAPTER REGISTRY CHECK ===\n")
    
    # Network adapter class key
    class_key = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
    
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, class_key)
    except Exception as e:
        print(f"Error opening key: {e}")
        return
    
    i = 0
    tap_adapters = []
    while True:
        try:
            subkey_name = winreg.EnumKey(key, i)
            subkey_path = f"{class_key}\\{subkey_name}"
            try:
                subkey = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, subkey_path)
                try:
                    desc, _ = winreg.QueryValueEx(subkey, "DriverDesc")
                    if any(x in desc.lower() for x in ['tap', 'protonvpn', 'openvpn', 'wireguard']):
                        # Check if adapter is enabled
                        try:
                            characteristics, _ = winreg.QueryValueEx(subkey, "Characteristics")
                            enabled = not (characteristics & 0x1)  # bit 0 = disabled
                        except:
                            enabled = True
                        
                        tap_adapters.append({
                            'path': subkey_path,
                            'desc': desc,
                            'subkey': subkey_name,
                            'enabled': enabled
                        })
                        status = "ENABLED" if enabled else "DISABLED"
                        print(f"  [{subkey_name}] {desc} - {status}")
                except FileNotFoundError:
                    pass
                winreg.CloseKey(subkey)
            except Exception:
                pass
            i += 1
        except OSError:
            break
    
    winreg.CloseKey(key)
    
    if not tap_adapters:
        print("  No TAP/VPN adapters found in registry")
        return
    
    # Try to enable disabled adapters
    print(f"\n  Found {len(tap_adapters)} VPN adapters")
    
    disabled = [a for a in tap_adapters if not a['enabled']]
    if disabled:
        print(f"  {len(disabled)} adapters are disabled, attempting to fix...")
        for adapter in disabled:
            try:
                subkey = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, adapter['path'], 0, winreg.KEY_SET_VALUE)
                # Remove the disabled flag
                try:
                    characteristics, _ = winreg.QueryValueEx(subkey, "Characteristics")
                    new_chars = characteristics & ~0x1  # Clear disabled bit
                    winreg.SetValueEx(subkey, "Characteristics", 0, winreg.REG_DWORD, new_chars)
                    print(f"    [FIXED] {adapter['desc']}")
                except FileNotFoundError:
                    print(f"    [SKIP] No Characteristics value")
                winreg.CloseKey(subkey)
            except Exception as e:
                print(f"    [ERROR] {adapter['desc']}: {e}")
    else:
        print("  All adapters are enabled in registry")
    
    # Also check the PnP device state
    print("\n  Checking PnP device state...")
    pnp_class = r"SYSTEM\CurrentControlSet\Enum\ROOT\NET"
    try:
        pnp_key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, pnp_class)
        j = 0
        while True:
            try:
                pnp_sub = winreg.EnumKey(pnp_key, j)
                pnp_path = f"{pnp_class}\\{pnp_sub}"
                try:
                    pnp_dev = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, pnp_path)
                    try:
                        svc, _ = winreg.QueryValueEx(pnp_dev, "Service")
                        if svc.lower() in ['tap0901', 'tapwindows', 'protonvpn']:
                            try:
                                config_flags, _ = winreg.QueryValueEx(pnp_dev, "ConfigFlags")
                                disabled = config_flags & 0x1
                                status = "DISABLED" if disabled else "ENABLED"
                                print(f"    [{pnp_sub}] Service={svc} - {status}")
                                if disabled:
                                    new_flags = config_flags & ~0x1
                                    winreg.SetValueEx(pnp_dev, "ConfigFlags", 0, winreg.REG_DWORD, new_flags)
                                    print(f"      [FIXED] Cleared disabled flag")
                            except FileNotFoundError:
                                print(f"    [{pnp_sub}] Service={svc} - no ConfigFlags")
                    except FileNotFoundError:
                        pass
                    winreg.CloseKey(pnp_dev)
                except Exception:
                    pass
                j += 1
            except OSError:
                break
        winreg.CloseKey(pnp_key)
    except Exception as e:
        print(f"    Error checking PnP: {e}")

if __name__ == "__main__":
    main()
