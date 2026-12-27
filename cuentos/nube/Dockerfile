# Trabajador de render HD para Cloud Run Jobs con GPU (NVIDIA L4). Se construye desde ~/blender/cuentos:
#   docker build -f nube/Dockerfile -t cuentos-render .
# Cloud Run monta los controladores en /usr/local/nvidia/lib64; EEVEE pide además EGL/OpenGL, que
# pone aquí glvnd. `comprobar.py` para el trabajo si Blender no ve la GPU, para no pagar un render por CPU.
FROM ubuntu:24.04
ARG BLENDER=5.2.2
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl xz-utils python3 \
      libegl1 libgl1 libglx0 libopengl0 libglvnd0 libgbm1 libvulkan1 libx11-6 libxrender1 libxfixes3 libxi6 libxkbcommon0 libxext6 libsm6 libice6 libuuid1 \
    && curl -fsSL "https://download.blender.org/release/Blender${BLENDER%.*}/blender-${BLENDER}-linux-x64.tar.xz" -o /tmp/b.tar.xz \
    && mkdir /opt/blender && tar xf /tmp/b.tar.xz -C /opt/blender --strip-components=1 \
    && rm -rf /tmp/b.tar.xz /opt/blender/*/scripts/addons_core/cycles/lib /var/lib/apt/lists/*
RUN mkdir -p /usr/share/glvnd/egl_vendor.d && printf '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}' > /usr/share/glvnd/egl_vendor.d/10_nvidia.json
ENV BLENDER=/opt/blender/blender PYTHONUNBUFFERED=1
WORKDIR /cuentos
COPY cuentos.json mayores.json gigantes.json zonas.json paleta.json cuentos_movimientos.py cuentos_cuaderno.py cuentos_laminas.py rostro.py pueblo.py definicion.py construir.py decorados.py trazo.py mayores.py mayores_mas.py gigantes.py gigantes_mas.py pintar.py paisajes.py selvas.py cuento.py trabajador.py ./
COPY recursos recursos
COPY nube/comprobar.py nube/entrada.sh ./
RUN useradd -m render && chmod +x entrada.sh
USER render
CMD ["./entrada.sh"]
