"""Лист 09. Линейная оценка для выбора номиналов, без моделей корпуса и межсоединений."""
from math import log10, pi, sin, cos

F = 40e6
PF = 1e-12


def parallel(*zs):
    return 1 / sum(1 / z for z in zs)


def path(harmonic, c_series=15, c_shunt=8.2, c_in=10, c_stray=0, c_switch=2, r_on=5.7):
    # Cключа целиком со стороны выбранного входа. Модель C_IN || 10 кОм по UG-673.
    jw = 2j * pi * F * harmonic
    z_xtal = 1 / (1 / 10000 + jw * (c_in + c_shunt + c_stray) * PF)
    z_through = r_on + 1 / (jw * c_series * PF) + z_xtal
    z_port = 1 / (1 / z_through + jw * c_switch * PF)
    return z_port, z_xtal / z_through


def tcxo(vpp, rise_ns, r_source, **kwargs):
    # Трапеция с заполнением 50 %. Время 10–90 % пересчитано на весь фронт.
    edges = rise_ns * 1e-9 * F / .8
    coeff = []
    for h in range(1, 202, 2):
        z_port, gain = path(h, **kwargs)
        x = h * pi * edges
        amplitude = 2 * vpp / (pi * h) * sin(x) / x
        coeff.append((h, amplitude * z_port / (z_port + 33 + r_source) * gain))
    def sample(phase):
        return sum(a.real * sin(phase * h) + a.imag * cos(phase * h) for h, a in coeff)
    # Вторая половина периода симметрична относительно среднего уровня.
    return 2 * max(abs(sample(pi * i / 1024)) for i in range(1024))


def external():
    # Синус, амплитуда на TP50 задана под нагрузкой. R583 параллельно ветви C895.
    z_port, gain = path(1, c_switch=1.4)
    z_bias = parallel(820, 820, z_port)
    z_ext = z_bias + 1 / (2j * pi * F * 1e-9)
    z_input = parallel(56.2, z_ext)
    return z_input, abs(gain * z_bias / z_ext)


if __name__ == '__main__':
    print('Оценка на 40 МГц. Все напряжения переменного сигнала указаны в В пик-пик.')
    print('TCXO: Vpp, фронт 10–90 % (нс), Rвых (Ом), Cдоп (пФ), Cin (пФ), Vpp на M12')
    for voltage, edge, rs, stray, cin in [
        (1.80, 1, 20, 0, 10), (1.80, 5, 20, 2, 10),
        (1.76 * .8, 5, 50, 3, 10), (1.84, .5, 0, 0, 0),
    ]:
        result = tcxo(voltage, edge, rs, c_in=cin, c_stray=stray)
        print(f'{voltage:.3f} {edge:4.1f} {rs:3} {stray:3} {cin:3} {result:.3f}')
    factor = 15 * 1.01 / (15 * 1.01 + 8.2 * .99)
    print(f'Емкостный делитель при Cin=0, C896 +1%, C897 −1% и 1,84 В: {factor*1.84:.3f} В.')
    c_load = 2 + 15 * 18.2 / (15 + 18.2)
    print(f'Нагрузка Y6 до учёта трассы и площадок: {c_load:.2f} пФ, запас до 15 пФ: {15-c_load:.2f} пФ.')
    z, gain = external()
    print(f'TP50: Zin={z:.2f} Ом, возвратные потери {-20*log10(abs((z-50)/(z+50))):.2f} дБ.')
    print(f'M12 при синусе 1,2 / 1,4 В на TP50: {1.2*gain:.3f} / {1.4*gain:.3f} В.')
    print('Модель не учитывает выбросы, DC-смещение M12, разброс параметров U43 и переходные процессы переключения.')
