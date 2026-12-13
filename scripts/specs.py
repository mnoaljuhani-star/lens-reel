"""Character specifications measured from the reference turnarounds.

Body values are fractions of H (floor to skull top, metres).  Face values
are head units (chin z=0 -> skull top z=1, face toward -Y).  See
CHARACTER_ANALYSIS.md for where each number comes from.
"""

SKIN_PORCELAIN = '#f1dcc8'

# ---------------------------------------------------------------- bodies
BODY_MALE = dict(
    pelvis=0.485, waist=0.565, chest=0.645, shoulder=0.745, shoulder_w=0.088, arm_angle=32,
    uparm=0.165, farm=0.145, hand=0.090, palm_w=0.024, hip=0.465, hip_w=0.048, knee=0.265,
    ankle=0.042, foot=0.135,
    radii=dict(pelvis=(0.070, 0.050), belly=(0.064, 0.046), waist=(0.060, 0.043),
               chest=(0.074, 0.050), chest_top=(0.066, 0.040), neck=0.0138, shoulder=0.023,
               bicep=0.0195, elbow=0.0140, forearm=0.0160, wrist=(0.0112, 0.0080),
               palm=(0.0205, 0.0082), knuck=(0.0215, 0.0072), finger=0.0040, thigh=0.035,
               thigh_mid=0.030, knee=0.020, calf=0.023, shin=0.0175, ankle=0.0120,
               ball=(0.019, 0.010), toe=(0.015, 0.008), heel=0.0135),
)


def _scaled(base, **over):
    d = {k: v for k, v in base.items() if k != 'radii'}
    r = dict(base['radii'])
    for k, v in over.items():
        if k == 'radii':
            r.update(v)
        else:
            d[k] = v
    d['radii'] = r
    return d


BODY_FEMALE = _scaled(BODY_MALE, shoulder=0.735, shoulder_w=0.076, chest=0.64, waist=0.57,
                      pelvis=0.49, hip_w=0.046, uparm=0.16, farm=0.14, hand=0.085, palm_w=0.021,
                      radii=dict(pelvis=(0.068, 0.048), belly=(0.056, 0.040), waist=(0.050, 0.038),
                                 chest=(0.062, 0.046), chest_top=(0.056, 0.036), neck=0.0108,
                                 shoulder=0.019, bicep=0.0155, elbow=0.0115, forearm=0.0130,
                                 wrist=(0.0095, 0.0068), palm=(0.0175, 0.0070),
                                 knuck=(0.0185, 0.0062), finger=0.0034, thigh=0.031,
                                 thigh_mid=0.026, knee=0.0175, calf=0.0195, shin=0.0145,
                                 ankle=0.0102, ball=(0.016, 0.0085), toe=(0.013, 0.007),
                                 heel=0.0115))

# ---------------------------------------------------------------- faces
FACE_DOCTOR_M = dict(
    w=[(0.0, 0.03), (0.04, 0.10), (0.12, 0.17), (0.25, 0.24), (0.40, 0.295), (0.55, 0.330),
       (0.70, 0.340), (0.82, 0.318), (0.92, 0.25), (0.975, 0.15), (1.0, 0.03)],
    df=[(0.0, 0.10), (0.06, 0.21), (0.15, 0.26), (0.30, 0.29), (0.50, 0.30), (0.70, 0.29),
        (0.85, 0.25), (0.95, 0.16), (1.0, 0.05)],
    db=[(0.0, 0.0), (0.06, 0.03), (0.15, 0.10), (0.30, 0.24), (0.45, 0.34), (0.60, 0.38),
        (0.75, 0.37), (0.88, 0.30), (0.96, 0.18), (1.0, 0.05)],
    p_front=2.8, p_back=2.1,
    nose=dict(top=0.63, tip=0.35, base=0.305, proj=0.095, w_bridge=0.03, w_tip=0.036,
              bulb=0.010, ala=0.016, curve=1.15),
    brow_ridge=0.014, cheek=0.012, muzzle=0.012, temple=0.006,
    chin=dict(proj=0.016, z=0.06, w=0.05),
    eye=dict(x=0.152, z=0.50, r=0.100, W=0.630, Au=0.235, Al=0.15, tilt=0.02, peak=0.12, pu=0.7,
             crease=0.05, sink=1.08, Phi=0.95, Psi=0.78, yaw=7,
             lash=[(18, 0.011, 0.15, 'U', 0.8, 0.0022)], liner=True),
    brows=dict(z=0.615, x0=0.045, x1=0.27, arch=0.032, apex=0.55, drop=0.035, width=0.038,
               thick=0.008, inner=1.0, outer=0.6),
    mouth=dict(z=0.235, w=0.074, upper=0.010, lower=0.013, color='#c98a7c', bow=0.003),
    ears=dict(z=0.41, h=0.25, w=0.075, d=0.05, y=0.035, out=24, tilt=8, inset=0.03),
    tints=[('blush', (0.20, 0.37), 0.075, '#e3807a', 0.85),
           ('lid', (0.152, 0.565), 0.05, '#e8a98c', 0.45)],
)

FACE_DOCTOR_F = dict(FACE_DOCTOR_M,
    w=[(0.0, 0.02), (0.04, 0.08), (0.12, 0.15), (0.25, 0.22), (0.40, 0.28), (0.55, 0.32),
       (0.70, 0.335), (0.82, 0.32), (0.92, 0.26), (0.975, 0.16), (1.0, 0.03)],
    nose=dict(top=0.62, tip=0.36, base=0.32, proj=0.075, w_bridge=0.024, w_tip=0.028,
              bulb=0.008, ala=0.012, curve=1.3),
    eye=dict(x=0.15, z=0.50, r=0.103, W=0.570, Au=0.374, Al=0.281, tilt=0.06, peak=0.25, pu=0.7,
             crease=0.035, sink=1.08, Phi=0.95, Psi=0.78, yaw=8,
             lash=[(30, 0.045, 0.45, 'U', 0.7, 0.0026), (8, 0.014, 0.1, 'L', 0.8, 0.0016)]),
    brows=dict(z=0.66, x0=0.06, x1=0.27, arch=0.045, apex=0.5, drop=0.05, width=0.012,
               thick=0.008, inner=0.8, outer=0.4),
    mouth=dict(z=0.24, w=0.045, upper=0.012, lower=0.016, color='#b3151f', bow=0.006),
    chin=dict(proj=0.012, z=0.05, w=0.04),
    ears=dict(z=0.42, h=0.2, w=0.1, d=0.045, y=0.04, out=18, tilt=6, inset=0.035),
    tints=[('blush', (0.20, 0.36), 0.08, '#e47a76', 0.95),
           ('lid', (0.15, 0.56), 0.05, '#d9b0a0', 0.35)],
)

FACE_PATIENT_FY = dict(FACE_DOCTOR_F,
    w=[(0.0, 0.02), (0.04, 0.075), (0.12, 0.14), (0.25, 0.21), (0.40, 0.27), (0.55, 0.315),
       (0.70, 0.335), (0.82, 0.325), (0.92, 0.27), (0.975, 0.17), (1.0, 0.03)],
    df=[(0.0, 0.10), (0.06, 0.20), (0.15, 0.25), (0.30, 0.28), (0.50, 0.29), (0.70, 0.28),
        (0.85, 0.24), (0.95, 0.16), (1.0, 0.05)],
    nose=dict(top=0.6, tip=0.37, base=0.33, proj=0.085, w_bridge=0.02, w_tip=0.026,
              bulb=0.008, ala=0.01, curve=1.35),
    eye=dict(x=0.145, z=0.50, r=0.106, W=0.585, Au=0.413, Al=0.296, tilt=0.05, peak=0.2, pu=0.65,
             crease=0.03, sink=1.08, Phi=0.95, Psi=0.78, yaw=8,
             lash=[(34, 0.05, 0.5, 'U', 0.7, 0.0026), (10, 0.016, 0.1, 'L', 0.8, 0.0016)]),
    mouth=dict(z=0.235, w=0.04, upper=0.013, lower=0.017, color='#b5131d', bow=0.007),
    tints=[('blush', (0.20, 0.35), 0.085, '#e07a78', 1.0)],
)

FACE_PATIENT_MY = dict(FACE_DOCTOR_M,
    w=[(0.0, 0.05), (0.04, 0.12), (0.12, 0.19), (0.25, 0.26), (0.40, 0.31), (0.55, 0.34),
       (0.70, 0.345), (0.82, 0.32), (0.92, 0.25), (0.975, 0.15), (1.0, 0.03)],
    nose=dict(top=0.62, tip=0.36, base=0.31, proj=0.09, w_bridge=0.03, w_tip=0.04,
              bulb=0.012, ala=0.018, curve=1.2),
    eye=dict(x=0.15, z=0.50, r=0.092, W=0.540, Au=0.328, Al=0.250, tilt=-0.01, peak=0.1, pu=0.7,
             crease=0.05, sink=1.08, Phi=0.95, Psi=0.78, yaw=7,
             lash=[(20, 0.02, 0.2, 'U', 1.0, 0.0024)]),
    brows=dict(z=0.61, x0=0.04, x1=0.26, arch=0.03, apex=0.5, drop=0.03, width=0.04,
               thick=0.018, inner=1.0, outer=0.6),
    mouth=dict(z=0.235, w=0.065, upper=0.011, lower=0.015, color='#c98378', bow=0.003),
    tints=[('blush', (0.20, 0.38), 0.07, '#e58c84', 0.7)],
)

FACE_PATIENT_ME = dict(FACE_DOCTOR_M,
    w=[(0.0, 0.03), (0.04, 0.10), (0.12, 0.16), (0.25, 0.23), (0.40, 0.28), (0.55, 0.315),
       (0.70, 0.33), (0.82, 0.315), (0.92, 0.26), (0.975, 0.16), (1.0, 0.03)],
    nose=dict(top=0.62, tip=0.33, base=0.28, proj=0.115, w_bridge=0.03, w_tip=0.045,
              bulb=0.02, ala=0.02, curve=1.05),
    eye=dict(x=0.15, z=0.51, r=0.089, W=0.525, Au=0.265, Al=0.234, tilt=-0.04, peak=0.0, pu=0.8,
             crease=0.07, sink=1.08, Phi=0.95, Psi=0.78, yaw=7,
             lash=[(18, 0.016, 0.15, 'U', 1.0, 0.002)]),
    brows=dict(z=0.62, x0=0.05, x1=0.25, arch=0.02, apex=0.45, drop=0.04, width=0.035,
               thick=0.016, inner=1.0, outer=0.6),
    mouth=dict(z=0.21, w=0.06, upper=0.008, lower=0.012, color='#c4867c', bow=0.002),
    ears=dict(z=0.40, h=0.28, w=0.14, d=0.055, y=0.04, out=28, tilt=6, inset=0.035),
    tints=[('blush', (0.20, 0.36), 0.08, '#e07d70', 0.85)],
    lines=True,
)

FACE_PATIENT_FE = dict(FACE_DOCTOR_F,
    w=[(0.0, 0.04), (0.04, 0.11), (0.12, 0.18), (0.25, 0.25), (0.40, 0.30), (0.55, 0.335),
       (0.70, 0.34), (0.82, 0.32), (0.92, 0.26), (0.975, 0.16), (1.0, 0.03)],
    nose=dict(top=0.6, tip=0.36, base=0.31, proj=0.075, w_bridge=0.026, w_tip=0.034,
              bulb=0.012, ala=0.014, curve=1.2),
    eye=dict(x=0.15, z=0.50, r=0.094, W=0.555, Au=0.328, Al=0.250, tilt=0.0, peak=0.1, pu=0.75,
             crease=0.06, sink=1.08, Phi=0.95, Psi=0.78, yaw=8,
             lash=[(26, 0.03, 0.35, 'U', 0.8, 0.0022), (8, 0.012, 0.1, 'L', 0.8, 0.0014)]),
    brows=dict(z=0.645, x0=0.055, x1=0.26, arch=0.035, apex=0.5, drop=0.04, width=0.014,
               thick=0.008, inner=0.8, outer=0.45),
    mouth=dict(z=0.23, w=0.05, upper=0.011, lower=0.014, color='#b8545a', bow=0.004),
    tints=[('blush', (0.20, 0.36), 0.08, '#e58a86', 0.8)],
    lines=True,
)

# ---------------------------------------------------------------- characters
SPECS = [
    dict(id='doctor_male', title='Male Doctor', H=1.80, head_frac=0.175, body=BODY_MALE,
         skin='#f0d8c2', face=FACE_DOCTOR_M, iris='#5f88b5',
         hair=dict(style='pompadour', color='#16100d'),
         beard=dict(kind='goatee_strap', color='#211816', thick=0.011),
         mustache=dict(color='#211816', z=0.045, span=1.05, droop=0.02, thick=0.012,
                       width=0.016),
         outfit='doctor', scrubs='#1e2a4a', coat='#f6f5f1', shoes='sneaker',
         accessories=('stethoscope', 'badge', 'pens')),
    dict(id='doctor_female', title='Female Doctor', H=1.70, head_frac=0.18, body=BODY_FEMALE,
         skin='#f2dccb', face=FACE_DOCTOR_F, iris='#4f7fbf',
         hair=dict(style='bun_swirl', color='#3a2a22'),
         outfit='doctor', scrubs='#5d6f9e', coat='#f6f5f1', shoes='sneaker',
         accessories=('stethoscope', 'badge', 'earrings')),
    dict(id='patient_female_young', title='Young Female Patient', H=1.64, head_frac=0.185,
         body=_scaled(BODY_FEMALE, radii=dict(calf=0.017, shin=0.013, knee=0.0155, ankle=0.0095)),
         skin='#f3e0d0', face=FACE_PATIENT_FY, iris='#3f7fd0',
         hair=dict(style='bun_center', color='#3b2a23',
                   headband=dict(color='#9cbad8', a0=28, a1=60)),
         outfit='gown', gown=dict(color='#f7f8fb', motif='fleur', ink='#6f8fd2', trim='#5f86c8',
                                  hem=0.30, neck='round', ties='back'),
         shoes='slipper', slipper='#f3f2ee', accessories=('wristband',)),
    dict(id='patient_male_young', title='Young Male Patient', H=1.78, head_frac=0.155,
         body=_scaled(BODY_MALE, radii=dict(neck=0.019)),
         skin='#efd5bd', face=FACE_PATIENT_MY, iris='#5a3a22',
         hair=dict(style='curly', color='#231a17'),
         beard=dict(kind='full_short', color='#1f1714', thick=0.016),
         mustache=dict(color='#1f1714', z=0.042, span=1.15, droop=0.025, thick=0.014,
                       width=0.02),
         outfit='gown_trousers', gown=dict(color='#e3ebf6', motif='diamond', ink='#7f9ad8',
                                           trim='#c9d6ea', hem=0.21, neck='v', ties='side'),
         trousers='#9fb6d6', shoes='slipper', slipper='#f4f3ef', accessories=('wristband',)),
    dict(id='patient_female_elderly', title='Elderly Female Patient', H=1.58, head_frac=0.175,
         body=_scaled(BODY_FEMALE, shoulder=0.73, neck_fwd=0.012,
                      radii=dict(pelvis=(0.074, 0.052), belly=(0.062, 0.046))),
         skin='#f0d6c4', face=FACE_PATIENT_FE, iris='#5b84b8',
         hair=dict(style='waves_bun', color='#c9c6c2', grey=True),
         outfit='gown_shawl', gown=dict(color='#eef1f7', motif='flower', ink='#8098cf',
                                        trim='#9fb3db', hem=0.20, neck='round', ties='back'),
         shawl='#a9c6de', shoes='slipper', slipper='#f2f0eb',
         accessories=('wristband', 'earrings', 'iv_stand'), designed=True),
    dict(id='patient_male_elderly', title='Elderly Male Patient', H=1.72, head_frac=0.17,
         body=_scaled(BODY_MALE, shoulder_w=0.082, neck_fwd=0.02,
                      radii=dict(neck=0.0145, bicep=0.016, forearm=0.0145, elbow=0.0128,
                                 thigh_mid=0.026, calf=0.019, shin=0.015)),
         skin='#efcfb5', face=FACE_PATIENT_ME, iris='#5a3b25',
         hair=dict(style='bald_sides', color='#cfcac4', grey=True),
         mustache=dict(color='#ebe6df', z=0.05, span=1.55, droop=0.05, thick=0.03, width=0.04,
                       grey=True, flip=0.02),
         outfit='gown_trousers', gown=dict(color='#cbd9ee', motif='plus', ink='#6f8bc8',
                                           trim='#b9cae6', hem=0.22, neck='wrap', ties='side'),
         trousers='#a9bddb', shoes='slipper', slipper='#8d8f93', slipper_felt=True,
         accessories=('wristband', 'glasses', 'cannula')),
]


def get(cid):
    for s in SPECS:
        if s['id'] == cid:
            return s
    raise KeyError(cid)
