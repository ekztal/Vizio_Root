"""Try default root/root SSH and, if it works, verify UID 0."""
import os
import sys
import paramiko

HOST = os.environ.get('VIZIO_TV', '192.168.1.17')


def attempt(password):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(HOST, port=22, username='root', password=password,
                       timeout=10, allow_agent=False, look_for_keys=False,
                       banner_timeout=10, auth_timeout=10)
        transport = client.get_transport()
        print('banner:', repr(transport.get_banner())[:200] if hasattr(transport, 'get_banner') else '')
        for cmd in ['id', "sed -n '/^Uid:/p;/^Gid:/p' /proc/self/status", 'uname -a',
                    'cat /etc/passwd | head -5', 'ls -la /']:
            stdin, stdout, stderr = client.exec_command(cmd, timeout=10)
            out = stdout.read().decode('utf-8', 'replace')
            err = stderr.read().decode('utf-8', 'replace')
            print('$ ' + cmd)
            print(out.strip()[:1200])
            if err.strip():
                print('stderr:', err.strip()[:300])
        client.close()
        return True
    except Exception as e:
        print('password %r -> %s' % (password, repr(e)[:300]))
        try:
            client.close()
        except Exception:
            pass
        return False


if __name__ == '__main__':
    passwords = sys.argv[1:] or ['root']
    for pw in passwords:
        print('trying root/%s' % pw)
        if attempt(pw):
            print('SSH LOGIN SUCCEEDED with root/' + pw)
            break
