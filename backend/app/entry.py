"""Phase 1 candidate executable entry, including its isolated Python ADO worker."""
import argparse
import json
import os
from pathlib import Path
import sys

def main():
    if '--ado-worker' in sys.argv:
        from app.repositories.ado_worker import run_safe
        run_safe()
        return
    parser=argparse.ArgumentParser()
    parser.add_argument('--check-runtime',action='store_true')
    parser.add_argument('--create-account',action='store_true')
    parser.add_argument('--guided-test',action='store_true')
    parser.add_argument('--test-root')
    parser.add_argument('--automated-checks-only',action='store_true')
    parser.add_argument('--trusted-https-test',action='store_true')
    parser.add_argument('--service-probe-config')
    parser.add_argument('--service-config')
    parser.add_argument('--stop-service-config')
    parser.add_argument('--check-service-config')
    parser.add_argument('--initialize-service-state',action='store_true')
    parser.add_argument('--port',type=int,default=8454)
    parser.add_argument('--certfile')
    parser.add_argument('--keyfile')
    args=parser.parse_args()
    if args.service_config or args.stop_service_config or args.check_service_config or args.initialize_service_state:
        from app.service_runtime import dispatch
        action='initialize' if args.initialize_service_state else 'run' if args.service_config else 'stop' if args.stop_service_config else 'check'
        raise SystemExit(dispatch(action,args.service_config or args.stop_service_config or args.check_service_config))
    if args.service_probe_config:
        from app.service_probe import run
        raise SystemExit(run(args.service_probe_config))
    if args.guided_test:
        from app.guided_test import run
        raise SystemExit(run(Path(args.test_root).resolve() if args.test_root else Path(sys.executable).parent.parent,
                             automated_only=args.automated_checks_only, trusted_https=args.trusted_https_test))
    if args.check_runtime:
        from app.repositories import windows_automation
        import bcrypt
        print(json.dumps({'frozen':bool(getattr(sys,'frozen',False)),'python':sys.version.split()[0],
                          'bcrypt':bcrypt.__version__,'adapter':'ado-ace16-candidate','automationAvailable':True}))
        return
    if args.create_account:
        from getpass import getpass
        from app.repositories.accounts import Accounts
        root=Path(os.environ['PROOF_STATE_ROOT'])
        username=input('Fresh proof username: ').strip()
        role=input('Role (admin/officer/guest): ').strip()
        password=getpass('Password: ')
        if password!=getpass('Confirm password: '): raise SystemExit('Password mismatch')
        Accounts(root / 'accounts.db').create(username,password,role)
        print('Fresh proof account created.')
        return
    if bool(args.certfile)!=bool(args.keyfile): parser.error('Supply both TLS files')
    if getattr(sys,'frozen',False) and not os.environ.get('PROOF_STATE_ROOT'):
        parser.error('Packaged candidate requires an isolated PROOF_STATE_ROOT')
    import uvicorn
    from app.main import create_app
    uvicorn.run(create_app(),host='127.0.0.1',port=args.port,proxy_headers=False,
                ssl_certfile=args.certfile,ssl_keyfile=args.keyfile)

if __name__=='__main__': main()
