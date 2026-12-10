import { useEffect } from "react";
import { useLocation } from "react-router-dom";

/**
 * Restablece la posición de scroll al cambiar de ruta.
 *
 * Sin esto, al abrir un hallazgo desde el final de la tabla la nueva página
 * conserva el desplazamiento anterior y aparece a mitad del contenido.
 */
export function ScrollToTop() {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
  }, [pathname]);

  return null;
}
