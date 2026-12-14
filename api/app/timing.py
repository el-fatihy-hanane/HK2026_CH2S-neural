"""Opt-in, per-request timings for the isolated lab. No request data."""
import os
import time
import json
from contextvars import ContextVar
from functools import wraps

active = os.getenv('HK_PROFILE')=='1'
trace = ContextVar('trace',default=None)


def begin():
    if active:
        trace.set([time.perf_counter_ns(),time.thread_time_ns(),{},time.perf_counter_ns()])


def mark(name):
    if active and (state:=trace.get()):
        wall,cpu = time.perf_counter_ns(),time.thread_time_ns()
        state[2][name] = round((wall-state[0])/1e6,4)
        if name not in ('dispatch','thread_return'):
            state[2][name+'.cpu'] = round(max(0,cpu-state[1])/1e6,4)
        state[:2] = wall,cpu


def reset_clock():
    if active and (state:=trace.get()):
        state[:2] = time.perf_counter_ns(),time.thread_time_ns()


def timed(name):
    def decorate(fn):
        if not active:
            return fn
        @wraps(fn)
        def inner(*args,**kwargs):
            start=time.perf_counter_ns()
            result=fn(*args,**kwargs)
            if (state:=trace.get()):
                state[2][name]=state[2].get(name,0)+(time.perf_counter_ns()-start)/1e6
            return result
        return inner
    return decorate


def finish(code):
    if active and (state:=trace.get()):
        mark('response')
        state[2]['server_ms']=round((time.perf_counter_ns()-state[3])/1e6-state[2].get('receive',0)-state[2].get('admission',0),4)
        print('PROFILE '+json.dumps(dict(code=code,**state[2])))
        trace.set(None)

