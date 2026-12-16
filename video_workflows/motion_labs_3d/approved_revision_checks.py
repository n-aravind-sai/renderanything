"""Frame and Foley checks used by the approved Shorts."""

from approved_short_revisions import ESCALATOR, GUARDRAIL, SHIP


def check_picture(key, plan, anchors):
    rows = [anchors[str(frame)] for frame in range(plan['count'])]
    if key == ESCALATOR:
        proof = rows[plan['events']['switch']:plan['beats'][2]['frame']]
        if rows[59]['slide']<.024 or not proof[-1]['stopped'] or proof[-1]['brake']!=1:
            raise RuntimeError('The comb did not move by two seconds or the steps did not stop.')
        if not all(row['camera']==1 for row in proof):
            raise RuntimeError('The cutaway camera moved through the switch and brake proof.')
        if any(name not in row['anchors'] or row['anchors'][name][2]<=0 for row in proof
               for name in ('moving','fixed','switch','brake')):
            raise RuntimeError('A proof landmark fell behind the camera.')
        return {'slide_by_two_seconds':rows[59]['slide'],'steps_stopped':True}
    if key == SHIP:
        contact = plan['events']['contact']+5
        start,end = rows[plan['beats'][2]['frame']+46],rows[contact]
        for row in (start,end):
            a, b, c = (row['points'][name] for name in ('tether','canister','stripe'))
            if not 0<a[0]<b[0]<c[0]<1080 or not all(0<p[1]<1920 and p[2]>0 for p in (a,b,c)):
                raise RuntimeError('The tether, canister, and outward stripe lost their left-to-right order.')
        if rows[59]['gap']<.98 or end['contact']!=1 or end['reveal']!=1:
            raise RuntimeError('The ship separation or cabin contact was incomplete.')
        return {'tether_and_wall_visible':True,'canister_contact_frame':contact}
    if key == GUARDRAIL:
        import math
        side,front,proof = plan['beats'][1:]
        compare = rows[side['frame']:side['stop']]
        through = rows[front['frame']:proof['stop']-8]
        if any(row['release'] for row in compare) or rows[59]['release']<.95:
            raise RuntimeError('The side/end anchor contrast was missing.')
        if len({str(row['camera']) for row in through})!=1 or through[-1]['kink']<.95:
            raise RuntimeError('The track-end proof lost its continuous angle or its kink.')
        finished = through[-1]['points']
        gap = math.dist(finished['bracket'][:2],finished['rail_anchor'][:2])
        if gap<40 or through[-1]['head']<1.45:
            raise RuntimeError('The cable shift and continuing head travel did not read.')
        return {'side_anchor_held':True,'end_anchor_released':True,'gap_px':round(gap,1)}
    raise KeyError(key)


def sound_cues(key,plan):
    event=plan['events']
    if key == ESCALATOR:
        replay=plan['beats'][2]['frame']
        return ((12,'thud',160,.22),(31,'catch',183,.20),(event['switch']+4,'metal',605,.17),
                (event['brake']+6,'catch',195,.18),(replay+5,'thud',161,.12))
    if key == SHIP:
        return ((event['split'],'metal',210,.12),(event['contact']+5,'metal',176,.12))
    if key == GUARDRAIL:
        return ((31,'catch',169,.18),(event['side']+14,'thud',103,.17),
                (event['impact'],'thud',115,.25),(event['bracket'],'catch',343,.21),
                (event['gap']+6,'metal',194,.20),(event['kink'],'crunch',105,.19))
    raise KeyError(key)
