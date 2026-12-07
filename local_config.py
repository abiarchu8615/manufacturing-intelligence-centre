from actual_client import ActualClient
from client import APIError
def connection_factory():
 import streamlit as st
 try:
  c=st.secrets['mic']
  if c.get('remote_research_approved') is not True: raise ValueError()
  return ActualClient(c['service_secret'],c['approved_host'])
 except Exception: raise APIError('Remote research deployment not approved or configured') from None
