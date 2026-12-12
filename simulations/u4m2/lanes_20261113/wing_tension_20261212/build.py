"""Assemble verified singleton and continuous replays without new solves."""
from evidence import certified
from sorties import assemble
from register import run
from continuous_replay import build

if __name__=="__main__":
    w,g,t,v,e=certified(True)
    assemble(w,g,v,True)
    run()
    build((w,g,t,v,e))
