"""Per-browser authentication gate; never enables local or remote inference."""
from cloud_config import connection_factory
from secure_connection import SecureConnection, HOST
KEY='_mic_authenticated_client'
NOTICE='_mic_auth_notice'

def clear_workspace(state):
    tmp=state.get('preview_tmp')
    try:
        if tmp is not None: tmp.cleanup()
    except OSError:
        pass
    finally:
        for key in list(state.keys()): del state[key]

def authenticate(state, username, password, factory):
    if state.get(KEY) is not None: raise RuntimeError('Already authenticated')
    clear_workspace(state)
    client=factory()
    try: identity=client.login(username,password)
    except Exception:
        clear_workspace(state); raise
    state[KEY]=client
    return identity

def validate(state):
    try: return state[KEY].status()
    except Exception:
        clear_workspace(state); raise

def signout(state):
    try: state[KEY].logout()
    finally: clear_workspace(state)

def gate(st):
    state=st.session_state
    if KEY not in state:
        message=state.get(NOTICE)
        if message: st.warning(message)
        st.subheader('Secure connection — synthetic accounts only')
        with st.form('mic_login',clear_on_submit=True):
            user=st.text_input('Synthetic username')
            password=st.text_input('Synthetic password',type='password')
            submitted=st.form_submit_button('Sign in')
        if submitted:
            try: authenticate(state,user,password,lambda:connection_factory(st.secrets))
            except Exception:
                state[NOTICE]='Authentication rejected or unavailable.'
            st.rerun()
        st.stop()
    # Callback runs before the next render, including widget events.
    def logout_callback():
        try: signout(state); state[NOTICE]='Gateway logout confirmed.'
        except Exception: state[NOTICE]='Local session cleared; gateway revocation not confirmed.'
    try: identity=validate(state)
    except Exception:
        state[NOTICE]='Session expired, revoked or unavailable. Sign in again.'
        st.rerun()
    with st.sidebar:
        st.success('Authenticated restricted HTTPS connection')
        st.text(identity['username']+' | '+identity['role'])
        st.button('Refresh secure status')
        st.button('Secure logout',on_click=logout_callback)
    if identity['role']!='researcher':
        st.info('Reviewer: connectivity status only. Researcher workspaces are restricted.')
        st.stop()
